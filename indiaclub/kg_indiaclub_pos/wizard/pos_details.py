from odoo import api, fields, models, tools, _


class KGPosDetails(models.TransientModel):
    _inherit = 'pos.details.wizard'

    print_type = fields.Selection([
        ('a4', 'A4'),
        ('terminal', 'Terminal'),
    ], 'Print Type', default='a4')

    def generate_report(self):
        product_list = []
        total_sales = 0.0
        net_sales = 0.0
        cashier_list = []
        category_list = []
        total_covers = 0
        total_checks = 0
        total_tips = 0
        total_discount = 0
        avg = 0
        user_currency = self.env.company.currency_id

        orders = self.env['pos.order'].search([
            ('state', 'in', ['paid', 'invoiced', 'done']),
            ('session_id.config_id', 'in', self.pos_config_ids.ids),
            ('date_order', '>', self.start_date),
            ('date_order', '<', self.end_date),
        ])
        config_names = [config.name for config in self.pos_config_ids]

        # Prepare high-level counters
        for order in orders:
            total_covers += order.customer_count
            emp_name = order.employee_id.name or order.user_id.name
            if emp_name not in cashier_list:
                cashier_list.append(emp_name)
            if order.amount_total == 0.0:
                total_checks += 1
            for line in order.lines:
                if line.product_id.name == 'Tips':
                    total_tips += line.price_subtotal_incl
                if line.price_unit < 0:
                    total_discount += -line.price_subtotal_incl
                total_discount += line.discount_amount
                cat = line.product_id.categ_id
                cat_name = cat.parent_id.name if cat.parent_id else cat.name
                if cat_name not in category_list:
                    category_list.append(cat_name)

        # Product categories + tax group analysis
        total_vat_5 = 0.0
        total_vat_7 = 0.0

        for category in category_list:
            qty = 0
            price_unit = 0
            price = 0
            discount = 0
            vat_5 = 0.0
            vat_7 = 0.0

            for order in orders:
                for line in order.lines:
                    cat = line.product_id.categ_id
                    cat_name = cat.parent_id.name if cat.parent_id else cat.name

                    if cat_name == category:
                        qty += line.qty
                        price_unit += line.price_subtotal
                        discount += line.discount
                        price += line.price_subtotal_incl

                        tax_result = line.tax_ids_after_fiscal_position.sudo().compute_all(
                            line.price_unit * (1 - (line.discount or 0.0) / 100.0),
                            user_currency,
                            line.qty,
                            product=line.product_id,
                            partner=line.order_id.partner_id or False,
                        )

                        for tax in tax_result['taxes']:
                            tax_obj = self.env['account.tax'].browse(tax['id'])
                            group_name = tax_obj.tax_group_id.name
                            # group_name = self.env['account.tax.group'].browse(tax['tax_group_id']).name
                            if group_name == 'VAT 5%':
                                vat_5 += tax['amount']
                            elif group_name == 'Municipality Fee 7%':
                                vat_7 += tax['amount']

            # Track total taxes for summary table
            total_vat_5 += vat_5
            total_vat_7 += vat_7

            product_list.append({
                'product_category': category,
                'quantity': qty,
                'price_wo_tax': price_unit,
                'discount': discount,
                'vat_5': vat_5,
                'vat_7': vat_7,
                'price_with_tax': price,
            })

        # Currency handling
        for record in orders:
            if user_currency != record.pricelist_id.currency_id:
                total_sales += record.pricelist_id.currency_id._convert(
                    record.amount_total, user_currency, record.company_id, record.date_order or fields.Date.today())
            else:
                total_sales += record.amount_total
            for line in record.lines:
                net_sales += line.price_subtotal

        # Payments
        payment_ids = self.env["pos.payment"].search([('pos_order_id', 'in', orders.ids)]).ids
        if payment_ids:
            self.env.cr.execute("""
                SELECT COALESCE(method.name->>%s, method.name->>'en_US') as name, sum(amount) total
                FROM pos_payment AS payment,
                      pos_payment_method AS method
                WHERE payment.payment_method_id = method.id
                    AND payment.id IN %s
                GROUP BY method.name
            """, (self.env.lang, tuple(payment_ids),))
            payments = self.env.cr.dictfetchall()
        else:
            payments = []

        if total_covers != 0:
            avg = net_sales / total_covers

        taxes = [
            {'name': 'VAT 5%', 'tax_amount': total_vat_5, 'base_amount': net_sales},
            {'name': 'Municipality Fee 7%', 'tax_amount': total_vat_7, 'base_amount': net_sales},
        ]

        data = {
            'date_start': self.start_date,
            'date_stop': self.end_date,
            'config_ids': self.pos_config_ids.ids,
            'config_names': config_names,
            'product_list': product_list,
            'cashier_list': cashier_list,
            'total_covers': total_covers,
            'total_checks': total_checks,
            'total_tips': total_tips,
            'total_discount': total_discount,
            'avg': avg,
            'user': self.create_uid.id,
            'print_type': self.print_type,
            'payments_new': payments,
            'taxes_new': taxes,
            'total': user_currency.round(total_sales),
            'net_sales': user_currency.round(net_sales),
        }
        return self.env.ref('point_of_sale.sale_details_report').report_action([], data=data)
