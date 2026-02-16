from datetime import datetime

from odoo import fields, models, _, api


class SalesReturn(models.TransientModel):
    _name = 'sales.return'

    from_date = fields.Date(string='From Date', required=True, default=lambda self: fields.Date.today())
    to_date = fields.Date(string='To Date', required=True, default=datetime.today())
    organisation_id = fields.Many2one('res.company', string='Organisation', required=True,
                                      default=lambda self: self.env.company)
    branch_line_ids = fields.Many2many('res.branch', string='Branch')

    # activity = fields.Char(string='Activity')
    product_ids = fields.Many2many('product.template', string='Product')
    product_category_id = fields.Many2one('product.category', string='Product Category')

    # sales_type = fields.Char(string='Sales Type', default="credit")

    def sales_return_pdf_report(self):
        """ Retrieve data for generating a report."""

        from_date = self.from_date
        to_date = self.to_date
        organisation_id = self.organisation_id
        product_ids = self.product_ids
        product_category_id = self.product_category_id
        domain = [('state', '=', 'return'), ('date_order', '>=', from_date),
                  ('date_order', '<=', to_date),
                  ('company_id', '=', organisation_id.id)]
        if product_ids:
            domain.append(('order_line.product_template_id', 'in', product_ids.ids))
            sales = self.env['sale.order'].search(domain)
        if product_category_id:
            domain.append(('order_line.product_template_id.categ_id', '=', product_category_id.id))
        if self.branch_line_ids:
            domain.append(('branch_id', 'in', self.branch_line_ids.ids))

        sales = self.env['sale.order'].search(domain)
        data = {
            'form': self.read()[0],
            'from_date': self.from_date,
            'to_date': self.to_date,
            'sales_return': [],
        }

        product_names = ', '.join(self.product_ids.mapped('name'))
        data['form']['product_ids'] = product_names
        # product_category_names = ', '.join(self.product_category_ids.mapped('name'))
        data['form']['product_category_id'] = self.product_category_id.name
        for sale in sales:
            if sale:
                for rec in sale.order_line:
                    product = rec.product_template_id.name
                    product_category = rec.product_template_id.categ_id.name
                    origin = rec.product_template_id.origin_id.name
                    qty_returned = rec.return_qty
                    returned_value = rec.return_qty * rec.price_unit
                    business_partner = sale.partner_id
                    sales_rep = sale.user_id
                    invoice_name = ''
                    invoice = rec.order_id.sale_id.order_line.invoice_lines.move_id.filtered(
                        lambda r: r.move_type in ('out_refund'))
                    if invoice:
                        invoice_name = invoice[0].name

                    sales_return = {
                        'branch': rec.order_id.branch_id.name,
                        'invoice_no': invoice_name,
                        'date': rec.order_id.date_order,
                        'product': product,
                        'product_category': product_category,
                        'origin': origin,
                        'qty_returned': qty_returned,
                        'returned_value': returned_value,
                        # 'sales_type': sales_type,    please add sales_type
                        'business_partner': business_partner.name,
                        'sales_rep': sales_rep.name,
                        'return_reason': rec.order_id.sale_return_reason
                    }
                    data['sales_return'].append(sales_return)

        return self.env.ref('kg_dunlop.action_print_sales_return_report').report_action(None, data=data)
