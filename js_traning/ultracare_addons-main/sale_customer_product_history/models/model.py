

from odoo import api, models, fields


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'



    date = fields.Date(string='Invoice Date')

    def get_product_history_data(self):
        values = []
        customer_id = self.order_id.partner_id
        purchase_order_line = self.env['purchase.order.line'].search(
            [('order_id.state', 'in', ('purchase', 'done')),('product_id','=',self.product_id.id)])
        for line in purchase_order_line:
            if line.product_id == self.product_id:
                values.append((0, 0, {'po_order_id':line.order_id.id,
                                          'partner_id': line.order_id.partner_id.id,
                                          'history_price': line.price_unit,
                                          'history_qty': line.product_qty,
                                          'history_total': (line.price_unit*line.product_qty),
                                          # 'customer_po_number_history' : order.client_order_ref,
                                          'invoice_date_history' : line.date_order,
                                          }))
        history_id = self.env['product.sale.order.history'].create({
            'product_id': self.product_id.id,
            'product_sale_history': values
        })

        return {
            'name': 'Product Purchase History',
            'view_mode': 'form',
            'res_model': 'product.sale.order.history',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': history_id.id
        }


