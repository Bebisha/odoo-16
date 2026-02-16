from collections import defaultdict

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request
from datetime import datetime
from dateutil.relativedelta import relativedelta


class MembershipController(http.Controller):

    @http.route('/membership/renew', type='http', website=True, auth='user', methods=['GET', 'POST'], csrf=False)
    def renew_membership(self, **kw):
        if not request.env.user:
            return request.redirect('/web/login?redirect=/membership/renew')

        partner = False
        error = False
        error_1 = False
        child = []
        if kw.get('mno'):
            partner_id = request.env['res.partner'].sudo().search([('membership_no', '=', kw['mno'].strip())], limit=1)
            if partner_id.exists():
                is_admin = request.env.user.has_group('base.group_system')
                logged_in_partner = request.env.user.partner_id

                if is_admin:
                    if partner_id.dependent_type == 'main':
                        partner = partner_id
                    else:
                        error = "You are not allowed to renew a dependent member directly."
                elif partner_id.id == logged_in_partner.id:
                    partner = partner_id
                else:
                    error = "You are not authorized to renew this membership."
                if not error and partner_id.membership_card_validity and partner_id.membership_card_validity < datetime.today().date():
                    error = "You cannot renew this membership now, as the grace period has expired. Please contact the India Club team."
                    partner = False

            else:
                error = "The given membership card number '%s' is not valid. Check the card number you entered." % kw[
                    'mno']

        if kw.get('child'):
            child = kw.get('child')

        values = {
            'child': child,
            'partner_id': partner,
            'currency_id': request.env.company.currency_id,
            'error': error,
        }

        if partner:

            partner_age = partner.age
            partner_dob = partner.dob
            partner_membership_type = partner.membership_type_id.name
            partner_mno = partner.membership_no
            dob = str(partner_dob)
            if dob != 'False':
                today = str(datetime.today().date())
                d1 = datetime.strptime(dob, '%Y-%m-%d')
                d2 = datetime.strptime(today, '%Y-%m-%d')
                delta = relativedelta(d2, d1)
                age_year = delta.years

                product_list = []
                product_ids_set = set()  # To store unique product IDs

                is_required_products = request.env['product.template'].sudo().search([('is_required', '=', True)])
                is_required_product_ids = is_required_products.ids
                partner_membership_type_record = request.env['member.category'].sudo().search(
                    [('name', '=', partner_membership_type)], limit=1)
                for product_id in is_required_product_ids:
                    product = request.env['product.template'].sudo().browse(product_id)
                    if (
                            product.membership
                            and product.age_from <= age_year
                            and product.age_to >= age_year
                            and partner_membership_type in product.membership_type_ids.mapped('name')
                    ):
                        product_list.append({
                            'product': product,
                            'price': product.list_price,
                            'has_adult_membership': product.has_adult_membership,
                            'is_required': product['is_required'],
                            'restrict_modify_qty': product['qty_restrict_modification'],
                            'taxes': product.taxes_id.ids,
                        })
                        product_ids_set.add(product.id)

                other_products_domain = [
                    ('membership', '=', True),
                    ('age_from', '<=', age_year),
                    ('age_to', '>=', age_year),
                    ('membership_type_ids', 'in', partner_membership_type_record.ids),
                    ('is_required', '=', False),
                ]
                other_product_ids = request.env['product.template'].sudo().search(other_products_domain,
                                                                                  order='list_price desc').ids

                for product_id in other_product_ids:
                    if product_id not in product_ids_set:
                        product = request.env['product.template'].sudo().browse(product_id)
                        product_list.append({
                            'product': product,
                            'price': product.list_price,
                            'has_adult_membership': product.has_adult_membership,
                            'is_required': product['is_required'],
                            'restrict_modify_qty': product['qty_restrict_modification'],
                            'taxes': product.taxes_id.ids,
                        })
                        product_ids_set.add(product.id)

                values.update({
                    'product_list': product_list,
                })
            else:
                error_1 = "Please update the dob for this member"
        values['error_1'] = error_1

        return request.render('kg_member_portal.kg_indiaclub_portal_membership_renewal_template_new', values)
    @http.route('/membership/renew/confirm', type='json', auth='public', website=True)
    def renew_membership_confirm(self, **kw):
        invoice_lines = kw.get('invoice_lines', [])
        if not invoice_lines:
            raise UserError("No invoice lines found.")

        product_ids = [line.get('product') for line in invoice_lines if 'product' in line]
        if not product_ids:
            raise UserError("No product IDs found in invoice lines.")

        product_ids = [int(pid) for pid in product_ids]

        existing_sale_orders = request.env['sale.order'].sudo().search([
            ('partner_id', '=', int(kw.get('partner_id'))),
            ('state', 'not in', ['cancel']),
            ('renewal_id', '!=', False)
        ])


        paid_invoices = existing_sale_orders.mapped('invoice_ids').filtered(
            lambda inv: inv.payment_state in ['paid', 'in_payment'])

        current_invoice_year = datetime.now().year

        product_exists_in_paid_invoices = False
        for inv in paid_invoices:
            invoice_year = inv.invoice_date.year
            if invoice_year == current_invoice_year:
                for line in inv.line_ids:
                    product_variant = request.env['product.product'].sudo().search([('id', '=', line.product_id.id)], limit=1)

                    product_template_id = product_variant.product_tmpl_id.id

                    product_variant_id = line.product_id.id
                    if product_variant_id:
                        if product_template_id and product_template_id in product_ids:
                            product_exists_in_paid_invoices = True
                            break
                if product_exists_in_paid_invoices:
                    break

        if product_exists_in_paid_invoices:
            raise UserError("Your Membership is already renewed Please check your order history"
            )

        else:
            print("No matching products found in paid invoices for the current year.")
        for order in existing_sale_orders:
            if order.state == 'sale' and not order.invoice_ids:
                raise UserError("The renewal is in progress. Kindly reach out to the administrator for more information."
                )

            if order.invoice_ids and all(inv.payment_state not in ['paid', 'in_payment'] for inv in order.invoice_ids):
                raise UserError(
                    "The renewal is in progress. Kindly reach out to the administrator for more information."
                )

        line_data = kw.get('invoice_lines', [])
        child_data = kw.get('child')

        if child_data:
            child_ids = [int(id_str) for id_str in child_data.split(',')]

            child_membership_map = {}
            type_counts = {'adult': 0, 'parent': 0, 'maid': 0}

            for child_id in child_ids:
                child = request.env['res.partner'].sudo().browse(child_id)
                membership_type = child.membership_type_id
                child_membership_map[child_id] = {
                    'membership_type': membership_type,
                    'name': child.name,
                }

                if membership_type.is_adult:
                    type_counts['adult'] += 1
                if membership_type.is_parent:
                    type_counts['parent'] += 1
                if membership_type.is_maid:
                    type_counts['maid'] += 1

            # Attach children to line items
            for item in line_data:
                product_id = item['product']
                product = request.env['product.template'].sudo().browse(product_id)

                matching_children = [
                    {'id': child_id, 'name': data['name']}
                    for child_id, data in child_membership_map.items()
                    if any(mt.id == data['membership_type'].id for mt in product.membership_type_ids_renew)
                ]
                item['children'] = matching_children

            matched = False
            for item in line_data:
                product_id = item['product']
                quantity = item['qty']
                product = request.env['product.template'].sudo().browse(product_id)

                associated_children = item.get('children', [])

                # ✅ Strict validation for each child-product mapping
                for child in associated_children:
                    child_type = child_membership_map[child['id']]['membership_type']

                    # If child is adult but product is parent-only
                    if child_type.is_adult and product.is_parent:
                        raise UserError(
                            f"Child '{child['name']}' is an Adult but product '{product.name}' is for Parent.")

                    # If child is parent but product is adult-only
                    if child_type.is_parent and product.is_adult:
                        raise UserError(
                            f"Child '{child['name']}' is a Parent but product '{product.name}' is for Adult.")

                    # If child is maid but product is not maid
                    if child_type.is_maid and not product.is_maid:
                        raise UserError(
                            f"Child '{child['name']}' is a Maid but product '{product.name}' is not for Maid.")

                # ✅ Quantity validations
                if type_counts['adult'] != 0 and any(mt.is_adult for mt in product.membership_type_ids_renew):
                    if int(quantity) != type_counts['adult']:
                        raise UserError(
                            f"The quantity of product '{product.name}' does not match the count of 'adult' membership types."
                        )
                    matched = True

                if type_counts['parent'] != 0 and any(mt.is_parent for mt in product.membership_type_ids_renew):
                    if type_counts['parent'] == 1 and product.is_both:
                        raise UserError(f"The product '{product.name}' is not correct for the dependent")
                    if type_counts['parent'] == 2 and not product.is_parent:
                        raise UserError(
                            f"The product '{product.name}' does not have 'is_parent' true while 'parent' count is 2."
                        )
                    if type_counts['parent'] == 2 and not product.is_both:
                        raise UserError(f"The product '{product.name}' is not correct for the dependent")
                    matched = True



                if type_counts['maid'] != 0 and any(mt.is_maid for mt in product.membership_type_ids_renew):
                    if int(quantity) != type_counts['maid']:
                        raise UserError(
                            f"The quantity of product '{product.name}' does not match the count of 'maid' membership types."
                        )
                    matched = True

                if type_counts['parent'] == 0 and product.is_parent:
                    raise UserError(
                        f"The product '{product.name}' does not match any dependent"
                    )
                if type_counts['maid'] == 0 and any(mt.is_maid for mt in product.membership_type_ids_renew):
                    raise UserError(
                        f"The product '{product.name}' does not match any dependent"
                    )
                if type_counts['adult'] == 0 and any(mt.is_adult for mt in product.membership_type_ids_renew):
                    raise UserError(
                        f"The product '{product.name}' does not match any dependent"
                    )

            if not matched:
                raise UserError('No product matches the membership types of the selected Dependent!')

        else:
            for item in line_data:
                product_id = item['product']
                product = request.env['product.template'].sudo().browse(product_id)

                if any(mt.is_adult or mt.is_parent or mt.is_maid for mt in product.membership_type_ids_renew):
                    raise UserError(
                        f"The product '{product.name}' with specific membership types cannot be selected without Dependent data.")

        lines = []
        sale_order_values = []

        for item in line_data:

            product = request.env['product.template'].sudo().browse(item['product'])
            children = item.get('children', [])

            if children:
                for child in children:
                    existing_entry = None

                    for entry in sale_order_values:
                        if entry[2]['name'] == product.name:
                            existing_entry = entry
                            break

                    if existing_entry:
                        if not product.is_both:
                            existing_entry[2]['product_uom_qty'] += 1

                        if child['id'] not in existing_entry[2]['member_ids']:
                            existing_entry[2]['member_ids'].append(child['id'])
                    else:

                        sale_order_vals = {
                            'name': product.name,
                            'product_template_id': product.id,
                            'product_id': product.product_variant_id.id,
                            'product_uom_qty': 1,
                            'product_uom': product.uom_id.id,
                            'price_unit': product.list_price,
                            'member_id': child['id'],
                            'member_ids': [child['id']],
                        }
                        sale_order_values.append((0, 0, sale_order_vals))

            else:
                sale_order_vals = {
                    'name': product.name,
                    'product_template_id': product.id,
                    'product_id': product.product_variant_id.id,
                    'product_uom_qty': float(item['qty']),
                    'product_uom': product.uom_id.id,
                    'price_unit': product.list_price,
                    'member_ids': [int(kw.get('partner_id'))],
                    'member_id': int(kw.get('partner_id')),
                }
                sale_order_values.append((0, 0, sale_order_vals))

        sale_order = request.env['sale.order'].sudo().search([
            ('partner_id', '=', int(kw.get('partner_id'))),
            ('state', 'in', ['draft']),
            ('renewal_id', '!=', False)
        ])

        if sale_order:
            sale_order.order_line = [(5, 0, 0)] + sale_order_values


        else:
            sale_order = request.env['sale.order'].sudo().create({
                'partner_id': int(kw.get('partner_id')),
                'order_line': sale_order_values,
                'require_payment': True,
            })

        partner_id = int(kw.get('partner_id'))
        partner = request.env['res.partner'].search([('id', '=', partner_id)])
        mno = partner.membership_no
        line_ids = [(0, 0, {
            'member_name': child.name,
            'surname': child.surname,
            'member_no': child.membership_no,
            'membership_type': child.membership_type_id.id,
        }) for child in partner.child_ids]
        product_line_ids = [(0, 0, {
            'product_id': sale.product_template_id.id,
            'qty': sale.product_uom_qty,
            'membership_fee': sale.price_unit * sale.product_uom_qty,
            'price': sale.price_unit,
            'dependent_ids': sale.member_ids.ids,
            'is_select': True,
        }) for sale in sale_order.order_line]

        if partner.membership_validity:
            expire = str(partner.membership_validity)
            today = str(datetime.today().date())
            d1 = datetime.strptime(expire, '%Y-%m-%d')
            d2 = datetime.strptime(today, '%Y-%m-%d')
            delta = relativedelta(d2, d1)

            if delta.years >= 1:
                penalty = request.env['penalty.product'].search([('years', '=', int(delta.years))])
                if penalty:
                    product_line_ids.append((0, 0, {
                        'product_id': penalty.product_id.id,
                        'membership_fee': penalty.amount,
                        'price': penalty.amount,
                        'qty': delta.years,
                        'membership_type_ids': [(6, 0, penalty.product_id.membership_type_ids.ids)],
                        'is_select': True,
                    }))

        renew_id = request.env['membership.renewal'].sudo().create({
            'membership_no': mno,
            'membership_no_previous': mno,
            'membership_category': partner.membership_type_id.id,
            'membership_category_previous': partner.membership_type_id.id,
            'membership_expiry_previous': partner.membership_validity,
            'partner_id': int(kw.get('partner_id')),
            'sale_id': sale_order.id,
            'total_fee': sale_order.amount_total,
            'line_ids': line_ids,
            'product_line_ids': product_line_ids,

        })

        data_list = kw.get('child').strip()
        if data_list:
            splited = data_list.split(',')
            my_list = []

            for rec in splited:
                my_list.append(int(rec))
            renew_id.partner_ids = my_list

        sale_order.write({'renewal_id': renew_id.id})
        return {
            'redirect_url': '/my/orders/%s/renewal_id?access_token=%s' % (
                sale_order.id, sale_order._portal_ensure_token())
        }

    @http.route('/membership/renew/get_price', type='json', auth='public', website=True)
    def get_membership_price(self, **kw):
        taxes = kw.get('taxes')
        TaxObj = request.env['account.tax']
        tax_ids = TaxObj.sudo().browse(taxes)
        if not tax_ids.exists():
            tax_ids = TaxObj
        product_id = request.env['product.template'].sudo().search([('membership', '=', True)])
        product = product_id if product_id.exists() else None
        partner_id = request.env['res.partner'].sudo().browse(kw.get('partner_id'))
        partner = partner_id if partner_id.exists() else None
        tax_values = product_id.taxes_id.compute_all(price_unit=kw.get('price_unit', 0.0) or 0.0,
                                                     quantity=kw.get('quantity', 0.0),
                                                     product=product, partner=partner)
        return tax_values['total_included']

    @http.route('/membership/confirm', type='http', website=True, auth='public', methods=['POST'], csrf=False)
    def confirm_membership(self, **kw):
        partner_id = request.env['res.partner'].sudo().browse(int(kw.get('partner_id')))
        # Additional logic if needed
        return request.render('kg_member_portal.kg_indiaclub_portal_membership_confirmation_template_new', {
            'partner_id': partner_id
        })