from odoo import models, fields, api, _


class PurchaseOrderWizard(models.TransientModel):
    _name = 'purchase.order.wizard'
    _description = 'Purchase order Request Type Wizard'

    vendor = fields.Many2one('res.partner', string='Vendor')
    material_request_id = fields.Many2one('material.request', string='Material request  Id')



    def action_done(self):

        self.material_request_id.vendor = self.vendor.id

        order_line = []
        if self.material_request_id.request_type == 'purchase_order':
            for line in self.material_request_id.order_line_ids:
                vals = (0, 0, {
                    'product_id': line.product_id.id,
                    'product_qty': line.quantity,
                    'price_unit': line.unit_price,
                    'price_subtotal': line.total_amount,

                })
                order_line.append(vals)
            print('order_line-------------',order_line)
            x = self.env['purchase.order'].create({
                'partner_id': self.vendor.id,
                "order_line": order_line})
            print('xxxxxxxx--------------------', x)

            self.material_request_id.state = 'create_purchase_order'


