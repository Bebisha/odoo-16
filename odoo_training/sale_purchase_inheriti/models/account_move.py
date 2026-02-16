from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = "account.move"

    related_sales_order_ids = fields.Many2many('sale.order', string='Related Sales Order')


    @api.onchange('related_sales_order_ids')
    def onchange_related_sales_order_ids(self):
        return {'domain': {'related_sales_order_ids': [('invoice_status', '!=', 'invoiced')]}}

    @api.onchange('related_sales_order_ids')
    def onchange_related_sales_order_ids(self):

        lines = self.invoice_line_ids
        for rec in self.related_sales_order_ids:
            for line in rec.order_line:
                lines += lines.new({
                    'product_id': line.product_id.id,
                    'quantity': line.product_uom_qty,
                    'price_unit': line.price_unit
                })

        self.invoice_line_ids = lines


