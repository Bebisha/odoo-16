from odoo import fields, models, _, api


class SaleRegister(models.TransientModel):
    _name = 'sale.register'

    partner_ids = fields.Many2many('res.partner', string='Customer')
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    organisation_id = fields.Many2one('res.company', string='Organisation', required=True,
                                      default=lambda self: self.env.company)

    def sale_register_pdf_report(self):
        """ Retrieve data for generating a report."""
        from_date_str = self.from_date.strftime('%d-%b-%y')
        to_date_str = self.to_date.strftime('%d-%b-%y')
        from_date = self.from_date
        to_date = self.to_date
        organisation_id = self.organisation_id
        partners = self.partner_ids
        if not partners:
            partners = self.env['res.partner'].search([])
        data = {
            'form': self.read()[0],
            'sale_register': [],
        }
        data['form']['from_date'] = from_date_str
        data['form']['to_date'] = to_date_str
        for partner in partners:
            invoice = self.env['account.move'].sudo().search(
                [('state', '=', 'posted'), ('move_type', '=', 'out_invoice'), ('company_id', '=', organisation_id.id),
                 ('invoice_date', '>=', from_date), ('invoice_date', '<=', to_date), ('partner_id', '=', partner.id)])
            for i in invoice:
                sale_id = i.line_ids.sale_line_ids.order_id
                for sale in sale_id:
                    sale_no = sale.name
                    if sale.state in ['sale', 'done']:
                        delivery = sale.picking_ids
                        count = 0
                        description = ''
                        landed_cost = 0

                        for rec in delivery:
                            landed = self.env['stock.landed.cost'].search([('picking_ids', '=', rec.id)])
                            for cost in landed:
                                landed_cost += cost.amount_total
                            count += 1
                            if count == 1:
                                description += rec.name
                            elif count > 1:
                                description += ',' + rec.name
                        invoice_no = i.name
                        invoice_date = i.invoice_date.strftime("%m/%d/%Y")
                        customer_name = i.partner_id
                        qty_delivered = sum(line.sale_line_ids.qty_delivered for line in i.line_ids)
                        total_product_uom_qty = sum(line.sale_line_ids.product_uom_qty for line in i.line_ids)
                        # trans_currency_with_symbol = f"{abs(i.amount_total_in_currency_signed)} {i.currency_id.symbol}"
                        trans_currency_with_symbol = abs(i.amount_total_in_currency_signed)
                        base_currency = abs(i.amount_total_signed)
                        currency = i.currency_id.name

                        sale_register = {
                            'sale_no': sale_no,
                            'invoice_no': invoice_no,
                            'invoice_date': invoice_date,
                            'customer_name': customer_name.name,
                            'total_product_qty': total_product_uom_qty,
                            'qty_delivered': qty_delivered,
                            'base_currency': base_currency,
                            'currency': currency,
                            'trans_currency_with_symbol': trans_currency_with_symbol,
                            'landed_cost': landed_cost,
                            'transfers': description
                        }
                        data['sale_register'].append(sale_register)
        #
        return self.env.ref('kg_dunlop.action_print_sale_register_report').report_action(None, data=data)
