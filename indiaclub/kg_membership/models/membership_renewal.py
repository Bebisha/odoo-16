from datetime import datetime
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MembershipRenewal(models.Model):
    _name = 'membership.renewal'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Member Name')
    member_id = fields.Many2one('member.registration')
    partner_id = fields.Many2one('res.partner', string='Member', required=True )
    line_ids = fields.One2many('membership.renewal.line', 'renewal_id')
    product_line_ids = fields.One2many('membership.products.line', 'product_line_id')
    club_member = fields.Boolean(string='Club Member')
    membership_category = fields.Many2one('member.category', string='Membership Category')
    membership_no = fields.Char(string='Membership No')
    membership_expiry = fields.Date(string='Membership Expiry Date New', default=lambda self: self._default_date())
    #previous membership details
    club_member_previous = fields.Boolean(string='Club Member')
    membership_category_previous = fields.Many2one('member.category', string='Membership Category', readonly=True)
    membership_no_previous = fields.Char(string='Membership No', readonly=True)
    membership_expiry_previous = fields.Date(string='Membership Expired On', readonly=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.user.company_id.id, index=1)

    rejoin_date = fields.Date(string='Rejoin Date')
    no_months = fields.Char(string='No of Months')
    invoice_amount = fields.Integer(string='Club Total Invoice Amount')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('cancel', 'Cancelled'),
        ('invoice', 'Invoiced'),
    ], string="States", required=True, tracking=True, default='draft')
    sale_sub_id = fields.Many2one('sale.order', string='Subscription')
    account_ids = fields.Many2many('account.move', readonly=True)
    # total_fee = fields.Float(compute='_compute_total_fee', store=True)
    total_fee = fields.Float(string="Total fee portal")
    sale_id = fields.Many2one('sale.order')
    account_state = fields.Selection(related='account_ids.payment_state')
    total_membership_fee = fields.Float(string='Total Membership Fee', compute='_compute_total_membership_fee')
    partner_ids = fields.Many2many('res.partner', relation='rel_partner')

    dependent_ids =  fields.Many2many('res.partner', relation='rel_dependents')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):

        # self.product_line_ids_dep = [(5, 0, 0)]
        self.dependent_ids = [(5, 0, 0)]
        if self.partner_id:
            if self.partner_id.membership_card_validity and self.partner_id.membership_card_validity < datetime.today().date():
                raise UserError(
                    'You cannot renew this membership now, as the grace period has expired. Please contact the India Club team.')
            self.dependent_ids = [(6, 0, self.partner_id.child_ids.filtered(
                lambda c: c.active and c.status == 'sexpire' and c.dependent_type not in ['wife', 'husband']).ids)]
            return {
                'domain': {
                    'dependent_ids': [('id', 'in', self.partner_id.child_ids.filtered(
                        lambda c: c.active and c.status == 'sexpire' and c.dependent_type not in ['wife',
                                                                                                  'husband']).ids)]
                }
            }

    def _compute_total_membership_fee(self):
        for record in self:
            selected_product_lines = record.product_line_ids.filtered(lambda line: line.is_select)
            total_fee = sum(selected_product_lines.mapped('membership_fee'))
            record.total_membership_fee = total_fee

    def lines(self, data):
        payment = self.env['account.payment']
        pay = []
        for account_line in data:
            payment = self.env['account.payment'].search([])
            for p in payment:
                if account_line.id in p.reconciled_invoice_ids.ids:
                    pay.append(p)
        return pay
        #     if payment:
        #         pay.append({
        #             'journal': payment.journal_id.name,
        #             'reference': payment.ref,
        #             'date': payment.payment_date,
        #             'amount': payment.amount,
        #         })
        # return pay

    def _default_date(self):
        today = datetime.today()
        # if today.month <= 3:
        #     return datetime(today.year, 3, 31).date()
        # else:
        return datetime(today.year + 1, 3, 31).date()

    # def action_approve(self):
    #     self.partner_id.write({'membership_validity':self.membership_expiry,
    #                            'membership_type_id':self.membership_category})
    #     sale_rec=self.env['sale.order'].search([('partner_id','=',self.partner_id.id),('name','=',self.sale_sub_id.name)])
    #     if sale_rec.state =='cancel':
    #         sale_rec.action_draft()
    #         sale_rec.write({'validity_date':self.membership_expiry,
    #                           'end_date':self.membership_expiry})
    #     else:
    #         sale_rec.write({'validity_date': self.membership_expiry,
    #                                            'end_date': self.membership_expiry})
    #     self.write({'state': 'approve'})

    def action_create_proforma(self):
        sale_order_values = []

        for line in self.product_line_ids.filtered(lambda x: x.is_select):
            product = line.product_id
            if any(dep.dependent_type == 'main' for dep in line.dependent_ids) and product.is_required :
                continue
            if any(dep.dependent_type == 'main' for dep in line.dependent_ids) and product.is_mnc:
                continue

            for dep in line.dependent_ids:
                if not any(mt.id == dep.membership_type_id.id for mt in product.membership_type_ids_renew):
                    raise UserError(
                        f"The dependent '{dep.name}' with membership type "
                        f"'{dep.membership_type_id.name}' is not valid for the product '{product.name}'."
                    )


            if not line.dependent_ids and any(
                    mt.is_adult or mt.is_parent or mt.is_maid for mt in product.membership_type_ids_renew
            ):
                raise UserError(
                    f"The product '{product.name}' requires dependent(s), but none were selected."
                )



            if line.dependent_ids:
                if product.is_both:
                    both_count = sum(1 for dep in line.dependent_ids)
                    if both_count != line.qty:
                        continue

                if line.qty != len(line.dependent_ids):
                    raise UserError(
                        f"The quantity of product '{product.name}' "
                        f"must match the number of dependents selected ({len(line.dependent_ids)})."
                    )



        # dependent_ids = self.product_line_ids.mapped("dependent_ids")
        # type_counts = {"adult": 0, "parent": 0, "maid": 0}
        # dep_map = {}
        #
        # for dep in dependent_ids:
        #     mt = dep.membership_type_id
        #     dep_map[dep.id] = {"membership_type": mt, "name": dep.name}
        #
        #     if mt.is_adult:
        #         type_counts["adult"] += 1
        #     if mt.is_parent:
        #         type_counts["parent"] += 1
        #     if mt.is_maid:
        #         type_counts["maid"] += 1
        #
        # matched = False
        #
        # for line in self.product_line_ids.filtered(lambda x: x.is_select):
        #     product = line.product_id
        #
        #     # children mapped to this product
        #     matching_dependents = [
        #         {"id": dep.id, "name": dep.name}
        #         for dep in line.dependent_ids
        #         if any(mt.id == dep.membership_type_id.id for mt in product.membership_type_ids_renew)
        #     ]
        #
        #     # Adult validation
        #     if type_counts["adult"] != 0 and any(mt.is_adult for mt in product.membership_type_ids_renew):
        #         if line.qty != type_counts["adult"]:
        #             raise UserError(
        #                 f"The quantity of product '{product.name}' does not match the count of 'adult' membership types."
        #             )
        #         matched = True
        #
        #     # Parent validation
        #     if type_counts["parent"] != 0 and any(mt.is_parent for mt in product.membership_type_ids_renew):
        #         if type_counts["parent"] == 1 and product.is_both:
        #             raise UserError(
        #                 f"The product '{product.name}' is not correct for the dependent"
        #             )
        #         if type_counts["parent"] == 2 and not product.is_parent:
        #             raise UserError(
        #                 f"The product '{product.name}' does not have 'is_parent' true while 'parent' count is 2."
        #             )
        #         if type_counts["parent"] == 2 and not product.is_both:
        #             raise UserError(
        #                 f"The product '{product.name}' is not correct for the dependent"
        #             )
        #         matched = True













        for line in self.product_line_ids.filtered(lambda x: x.is_select):
            product = line.product_id
            sale_order_vals = {
                'name': product.name,
                'product_template_id': product.id,
                'product_id': product.product_variant_id.id,
                'product_uom_qty': line.qty,
                'product_uom': product.uom_id.id,
                'price_unit': line.price,
                'member_ids': [(6, 0, line.dependent_ids.ids)] if line.dependent_ids else [],

            }
            sale_order_values.append((0, 0, sale_order_vals))

        if sale_order_values:
            sale_order = self.env['sale.order'].sudo().create({
                'partner_id': self.partner_id.id,
                'back_renewal_id': self.id,
                'order_line': sale_order_values,
            })

        else:
            raise UserError('No products selected.')

        self.write({'state': 'confirm', 'sale_id': sale_order.id})

    def action_reject(self):
        self.write({'state': 'reject'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    @api.onchange('partner_id')
    def onchange_membername(self):


        for rec in self:
            rec.line_ids = False
            rec.product_line_ids = False
            rec.membership_category_previous = rec.partner_id.membership_type_id
            rec.membership_no_previous = rec.partner_id.membership_no
            rec.membership_expiry_previous = rec.partner_id.membership_validity
            rec.membership_no = rec.partner_id.membership_no

            member_vals = []

            # Add main member details
            member_vals.append(
                (0, 0, {
                    'member_name': rec.partner_id.display_name,  # Main member name
                    'member_id': rec.partner_id,  # Main member name
                    # 'surname': rec.partner_id.surname,  # Main member surname
                    'member_no': rec.partner_id.membership_no,
                    'membership_type': rec.partner_id.membership_type_id,
                    # 'age': rec.partner_id.age
                }),
            )

            # Add dependent members
            for line in rec.partner_id.child_ids:
                member_vals.append(
                    (0, 0, {
                        'member_name': line.display_name,
                        'member_id': line,
                        # 'surname': line.surname,
                        'member_no': line.membership_no,
                        'membership_type': line.membership_type_id,
                        # 'age': line.age
                    }),
                )

            rec.line_ids = member_vals
            if self.partner_id:
                partner_dob = self.partner_id.dob
                dob = str(partner_dob)
                if dob != 'False':
                    today = str(datetime.today().date())
                    d1 = datetime.strptime(dob, '%Y-%m-%d')
                    d2 = datetime.strptime(today, '%Y-%m-%d')
                    delta = relativedelta(d2, d1)
                    age_year = delta.years

                product_list = []
                product_ids_set = set()
                # Fetch is_required products
                is_required_products = self.env['product.template'].sudo().search([('is_required', '=', True)])
                partner_membership_type_record = self.env['member.category'].sudo().search(
                    [('name', '=', self.membership_category_previous.name)], limit=1)
                # Include is_required products if they meet other criteria
                for product in is_required_products:
                    if (
                            product.membership
                            and product.age_from <= age_year
                            and product.age_to >= age_year
                            and self.membership_category_previous in product.membership_type_ids
                    ):
                        product_list.append((0, 0, {
                            'product_id': product.id,
                            'membership_fee': product.list_price,
                            'price': product.list_price,
                            'membership_type_ids': [(6, 0, product.membership_type_ids.ids)],
                        }))
                        product_ids_set.add(product.id)

                other_products_domain = [
                    ('membership', '=', True),
                    ('age_from', '<=', age_year),
                    ('age_to', '>=', age_year),
                    ('membership_type_ids', 'in', partner_membership_type_record.ids),
                    ('is_required', '=', False),  # Exclude is_required products
                ]

                other_product_ids = self.env['product.template'].sudo().search(other_products_domain,
                                                                               order='list_price desc').ids

                for product_id in other_product_ids:
                    if product_id not in product_ids_set:
                        product = self.env['product.template'].sudo().browse(product_id)
                        product_list.append((0, 0, {
                            'product_id': product.id,
                            'membership_fee': product.list_price,
                            'price': product.list_price,
                            'membership_type_ids': [(6, 0, product.membership_type_ids.ids)],
                        }))

                if self.membership_expiry_previous:
                    expire = str(self.membership_expiry_previous)
                    today = str(datetime.today().date())
                    d1 = datetime.strptime(expire, '%Y-%m-%d')
                    d2 = datetime.strptime(today, '%Y-%m-%d')
                    delta = relativedelta(d2, d1)
                    if delta.years >= 1:
                        penalty = self.env['penalty.product'].search([('years', '=', int(delta.years))])
                        if penalty:
                            product_list.append((0, 0, {
                                'product_id': penalty.product_id.id,
                                'membership_fee': penalty.amount,
                                'price': penalty.amount,
                                'qty': delta.years,
                                'membership_type_ids': [(6, 0, penalty.product_id.membership_type_ids.ids)],
                                'is_select': True,
                            }))

                rec.product_line_ids = product_list

    @api.onchange('partner_id')
    def get_subscription_id(self):
        if self.partner_id:
            for rec in self:
                return {'domain': {'sale_sub_id': [('partner_id', 'in', rec.partner_id.ids)]}}

    @api.model
    def get_values_for_website(self, member):
        if member:
            member_id = self.env['res.partner'].sudo().search([('id', '=', member)])
            return {'membership_no': member_id.membership_no, 'membership_category': member_id.membership_type_id.id, }

    @api.depends('line_ids.fee')
    def _compute_total_fee(self):
        for record in self:
            record.total_fee = sum(record.line_ids.mapped('fee'))

    def create_invoice(self):
        # data_config = self.env['res.config.settings'].search([])
        for line in self.product_line_ids.filtered(lambda x: x.is_select):
            product = line.product_id
            if any(dep.dependent_type == 'main' for dep in line.dependent_ids) and product.is_required:
                continue
            if any(dep.dependent_type == 'main' for dep in line.dependent_ids) and product.is_mnc:
                continue

            for dep in line.dependent_ids:
                if not any(mt.id == dep.membership_type_id.id for mt in product.membership_type_ids_renew):
                    raise UserError(
                        f"The dependent '{dep.name}' with membership type "
                        f"'{dep.membership_type_id.name}' is not valid for the product '{product.name}'."
                    )


            if not line.dependent_ids and any(
                    mt.is_adult or mt.is_parent or mt.is_maid for mt in product.membership_type_ids_renew
            ):
                raise UserError(
                    f"The product '{product.name}' requires dependent(s), but none were selected."
                )
            if line.dependent_ids:
                # ✅ Special case: if product.is_both, skip mismatch qty check
                if product.is_both:
                    both_count = sum(1 for dep in line.dependent_ids)
                    if both_count != line.qty:
                        continue

                if line.qty != len(line.dependent_ids):
                    raise UserError(
                        f"The quantity of product '{product.name}' "
                        f"must match the number of dependents selected ({len(line.dependent_ids)})."
                    )
        if self.sale_id:
            for obj in self:
                if obj.sale_id.state not in ('sale', 'done'):
                    raise UserError(_('You cannot create invoice without confirming sale order'))

                if obj.sale_id.invoice_status == 'to invoice':
                    invoice_lines = []
                    for line in obj.sale_id.order_line:
                        vals = {
                            'name': line.name,
                            'price_unit': line.price_unit,
                            'quantity': line.product_uom_qty,
                            'product_id': line.product_id.id,
                            'member_id': line.member_id.id,
                            'member_ids': [(6, 0, line.member_ids.ids)] if line.member_ids else [],
                            'product_uom_id': line.product_uom.id,
                            'back_renewal_id':self.id,
                            'tax_ids': [(6, 0, line.tax_id.ids)],
                            'sale_line_ids': [(6, 0, [line.id])],
                        }
                        invoice_lines.append((0, 0, vals))
                    if self.partner_ids:
                        for partner in self.partner_ids:
                            if partner.membership_validity:
                                expire = str(partner.membership_validity)
                                today = str(datetime.today().date())
                                d1 = datetime.strptime(expire, '%Y-%m-%d')
                                d2 = datetime.strptime(today, '%Y-%m-%d')
                                delta = relativedelta(d2, d1)
                                if delta.years >= 1:
                                    penalty = self.env['penalty.product'].search(
                                        [('years', '=', int(delta.years))])
                                    if penalty:
                                        invoice_lines.append((0, 0, {
                                            'product_id': penalty.product_id.id,
                                            'quantity': delta.years,
                                            'price_unit': penalty.amount,
                                            'product_uom_id': penalty.product_id.uom_id.id

                                        }))

                    if invoice_lines:
                        invoice_id = self.env['account.move'].create({
                            'move_type': 'out_invoice',
                            'invoice_origin': self.sale_id.name,
                            'invoice_user_id': self.sale_id.user_id.id,
                            'partner_id': self.sale_id.partner_invoice_id.id,
                            'currency_id': self.sale_id.pricelist_id.currency_id.id,
                            'invoice_line_ids': invoice_lines,
                            'renewal_id': self.id,
                        })
                        invoice_id.action_post()
                        (self.sale_id.payment_id.line_ids + self.sale_id.invoice_ids.line_ids).filtered(
                            lambda
                                line: line.account_id == self.sale_id.payment_id.destination_account_id and not line.reconciled
                        ).reconcile()
        else:

            sale_order_values = []

            for line in self.product_line_ids.filtered(lambda x: x.is_select):
                product = line.product_id
                sale_order_vals = {
                    'name': product.name,
                    'product_template_id': product.id,
                    'product_id': product.product_variant_id.id,
                    'product_uom_qty': line.qty,
                    'product_uom': product.uom_id.id,
                    'price_unit': line.price,
                    'member_ids': [(6, 0, line.dependent_ids.ids)] if line.dependent_ids else [],
                }
                sale_order_values.append((0, 0, sale_order_vals))

            if sale_order_values:
                sale_order = self.env['sale.order'].sudo().create({
                    'partner_id': self.partner_id.id,
                    'back_renewal_id':self.id,
                    'order_line': sale_order_values,
                })
                self.write({'sale_id': sale_order.id})
            else:
                raise UserError('No products selected.')
            for obj in self:
                if obj.sale_id.state not in ('sale', 'done'):
                    obj.sale_id.action_confirm()

                if obj.sale_id.invoice_status == 'to invoice':
                    invoice_lines = []
                    for line in obj.sale_id.order_line:
                        vals = {
                            'name': line.name,
                            'price_unit': line.price_unit,
                            'quantity': line.product_uom_qty,
                            'product_id': line.product_id.id,
                            'member_id': line.member_id.id,
                            'member_ids': [(6, 0, line.member_ids.ids)] if line.member_ids else [],
                            'product_uom_id': line.product_uom.id,
                            'tax_ids': [(6, 0, line.tax_id.ids)],
                            'sale_line_ids': [(6, 0, [line.id])],
                        }
                        invoice_lines.append((0, 0, vals))
                    if self.partner_ids:
                        for partner in self.partner_ids:
                            if partner.membership_validity:
                                expire = str(partner.membership_validity)
                                today = str(datetime.today().date())
                                d1 = datetime.strptime(expire, '%Y-%m-%d')
                                d2 = datetime.strptime(today, '%Y-%m-%d')
                                delta = relativedelta(d2, d1)
                                if delta.years >= 1:
                                    penalty = self.env['penalty.product'].search(
                                        [('years', '=', int(delta.years))])
                                    if penalty:
                                        invoice_lines.append((0, 0, {
                                            'product_id': penalty.product_id.id,
                                            'quantity': delta.years,
                                            'price_unit': penalty.amount,
                                            'product_uom_id': penalty.product_id.uom_id.id

                                        }))

                    if invoice_lines:
                        invoice_id = self.env['account.move'].create({
                            'move_type': 'out_invoice',
                            'invoice_origin': self.sale_id.name,
                            'invoice_user_id': self.sale_id.user_id.id,
                            'partner_id': self.sale_id.partner_invoice_id.id,
                            'currency_id': self.sale_id.pricelist_id.currency_id.id,
                            'invoice_line_ids': invoice_lines,
                            'renewal_id': self.id,
                        })
                        invoice_id.action_post()
                        (self.sale_id.payment_id.line_ids + self.sale_id.invoice_ids.line_ids).filtered(
                            lambda
                                line: line.account_id == self.sale_id.payment_id.destination_account_id and not line.reconciled
                        ).reconcile()


        self.write({'state': 'invoice', 'account_ids': [(6, 0, [invoice_id.id])]})
        today = datetime.today()
        exp_date = datetime(today.year + 1, 3, 31).date()
        invoice_id.partner_id.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
        if invoice_id.partner_id.membership_type_id.is_family:
            if invoice_id.partner_id.child_ids:
                for rec in invoice_id.partner_id.child_ids:
                    age_year = rec.age
                    if int(age_year.split(' ')[0]) < 21 or (rec.dependent_type in ('wife', 'husband') and not rec.late):
                        rec.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

        if self.partner_ids:
            for partner in self.partner_ids:
                partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Customer Invoice',
            'view_mode': 'form',
            'res_model': 'account.move',
            'res_id': invoice_id.id,
            'target': 'current',
        }

    def action_view_so(self):
        return {
            'name': 'Sale Order',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'sale.order',
            'res_id': self.sale_id.id,
        }

    def action_view_accounts(self):
        if self.account_ids:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Accounts',
                'view_mode': 'tree,form',
                'res_model': 'account.move',
                'domain': [('id', 'in', self.account_ids.ids)],
                'context': {'default_partner_id': self.partner_id.id}
            }


class MembershipRenewalLine(models.Model):
    _name = 'membership.renewal.line'

    renewal_id = fields.Many2one('membership.renewal')
    surname = fields.Char(string='Surname')
    member_name = fields.Char(string='Member Name')
    member_no = fields.Char(string='Membership No')
    new_member_no = fields.Char(string='New Member No')
    age = fields.Char(string='Age')
    type = fields.Char(string='Member Type')
    membership_type = fields.Many2one('member.category', string='Membership Type')
    member_id = fields.Many2one('res.partner', string='Member')
    expiry = fields.Date(string='Expiry Date')
    dob = fields.Date(string='Dob')
    fee = fields.Float(string='Fee', compute='_compute_fee', store=True)

    @api.depends('membership_type')
    def _compute_fee(self):
        for record in self:
            if record.membership_type:
                # Perform computation logic to calculate the fee based on membership_type_id
                # Example logic:
                record.fee = record.membership_type.prod_id.list_price
            else:
                record.fee = 0.0


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    p_id = fields.Char()
    mno = fields.Char()
    rejoin_date = fields.Date()
    membership_expiry = fields.Date()


class MembershipProductsLine(models.Model):
    _name = 'membership.products.line'

    product_id = fields.Many2one('product.template', string='Product')
    membership_fee = fields.Float(string='Membership Fee')
    price = fields.Float(string='Membership Fee')
    qty = fields.Integer(default=1)
    membership_type_ids = fields.Many2many('member.category')
    product_line_id = fields.Many2one('membership.renewal')
    is_select = fields.Boolean(string="Select", default=False)
    dependent_renewal_id = fields.Many2one('dependent.renewal')
    dependent_ids = fields.Many2many('res.partner', string='Dependents')


    @api.onchange('qty')
    def compute_membership_fee(self):
        for order in self:
            if order.qty and order.price:
                order.membership_fee = order.qty * order.price


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_post(self):
        sale_renewal = self.line_ids.sale_line_ids.order_id.renewal_id
        sale_renewal_back = self.line_ids.sale_line_ids.order_id.back_renewal_id
        sale_dep_renewal = self.line_ids.sale_line_ids.order_id.dep_renewal_id
        today = datetime.today()
        exp_date = datetime(today.year + 1, 3, 31).date()

        if sale_renewal_back:

            sale_renewal_back.partner_id.write({'membership_validity': exp_date, 'active': True, 'status': 'active'})
            sale_renewal_back.write({'state': 'invoice', 'account_ids': self.ids})

            if sale_renewal_back.partner_id.membership_type_id.is_family:
                if sale_renewal_back.partner_id.child_ids:
                    for rec in sale_renewal_back.partner_id.child_ids:
                        age_year = rec.age
                        if int(age_year.split(' ')[0]) < 21 or (
                                rec.dependent_type in ('wife', 'husband') and not rec.late):
                            rec.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
            existing_depents = self.line_ids.sale_line_ids.mapped('member_ids')
            print('self.line_ids.sale_line_ids',self.line_ids.sale_line_ids)

            if existing_depents:
                for partner in existing_depents:
                    partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
                # sale_renewal_back.write({'state': 'invoiced'})
        if sale_renewal:

            sale_renewal.partner_id.write({'membership_validity': exp_date, 'active': True, 'status': 'active'})
            sale_renewal.write({'state': 'invoice', 'account_ids': self.ids})

            if sale_renewal.partner_id.membership_type_id.is_family:
                if sale_renewal.partner_id.child_ids:
                    for rec in sale_renewal.partner_id.child_ids:
                        age_year = rec.age
                        if int(age_year.split(' ')[0]) < 21 or (rec.dependent_type in ('wife', 'husband') and not rec.late):
                            rec.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

            if sale_renewal.partner_ids:
                if sale_renewal.partner_ids:
                    for partner in sale_renewal.partner_ids:
                        partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

        if sale_dep_renewal:
            existing_depents = self.line_ids.sale_line_ids.mapped('member_ids')

            if existing_depents:
                for partner in existing_depents:
                    partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
                sale_dep_renewal.write({'state': 'invoiced'})
        # nn

        return super(AccountMove, self).action_post()
