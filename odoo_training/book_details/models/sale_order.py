from odoo import models, fields,api,_


class SaleOrder(models.Model):
    _inherit = "sale.order"

    product_reservation_id = fields.Many2one('product.reservation',  string='Product Reservation')
    # product_reservation_line_id = fields.Many2one("")

    # sale_order =env['sale.order'].create({'customer_id':customer_id,})

    @api.onchange('partner_id')
    def onchange_partner(self):
        self.order_line = False
        reserved_product = self.env['product.reservation'].search([('customer_id', '=', self.partner_id.id),])
        for record in reserved_product.order_line_ids:
            order_line_list = [(0, 0, {
                    'product_id': record.product_id.id,
                    'product_uom_qty': record.quantity,
            })]
            self.write({'order_line': order_line_list})

            #         vals = (0, 0, {
            #             'product_id': line.product_id.id,
            #             'product_qty': line.quantity,
            #             'price_unit': line.unit,
            #             'price_subtotal': line.amount,
            #
            #         })
            #         order_line_list.append(vals)
            # print('order_line-------------',order_line_list)
        # x = self.env['sale.order'].create({
        #     'partner_id': self.customer.id,
        #     "order_line": order_line_list})
        # print('xxxxxxxx--------------------', x)

    # @api.onchange('partner_id')
    # def onchange_partner(self):
    #     self.order_line = False
    #     products = self.env['product.reservation'].search([
    #         ('customer_id', '=', self.partner_id.id),
    #     ])
    #     for record in products.product_order_line_ids:
    #         self.write({'order_line': [(0, 0, {
    #             'product_id': record.product_id.id,
    #             'name': record.description,
    #             # 'product_qty': line.quantity,
    #             # 'price_unit': line.unit_price,
    #             # 'price_subtotal': line.subtotal,
    #         })]
    #                     })

    # @api.model
    # def product_reservation_line(self):
    #     reseved_product = self.env['product.reservation'].search([('customer_id', '=', self.partner_id)])
    #     sale_order = self.env['sale.oder'].create{('partner_id': self.product_reservation_id.customer_id)}
    #     for reseved_product in reseved_products:
    #         sale_oder_line = self.env['sale.order.line'].create({
    #             "order_line": sale_order.id,
    #             'product_id': reseved_product.customer.id,
    #
    #         })
    #         sale_oder_line.action_conform
    #         return True
