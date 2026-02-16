from odoo import api, models


class KGSaleOrder(models.Model):
    _inherit = "sale.order"

    @api.model
    def create_sale_order(self):
        sale_order = self.env['sale.order'].search([])

        return sale_order.read()

    @api.model
    def get_draft_sale_orders(self):
        draft_sale_orders = self.env['sale.order'].search([('state', '=', 'draft')])
        print('draft_sale_orders',draft_sale_orders)
        return draft_sale_orders.read()

    @api.model
    def get_sale_sale_orders(self):
        sale_sale_orders = self.env['sale.order'].search([('state', '=', 'sale')])
        print("sale_sale_orders",sale_sale_orders)
        return sale_sale_orders.read()

    @api.model
    def get_sent_sale_orders(self):
        sent_sale_orders = self.env['sale.order'].search([('state', '=', 'sent')])
        print("sale_sale_orders", sent_sale_orders)
        return sent_sale_orders.read()

    @api.model
    def delete_sale_orders(self,order_id):
        print("oder_id",order_id)
        id =order_id['id']
        print("id",id)
        delete_orders = self.env['sale.order'].search([('id' ,'=' ,id)])
        delete_sale = delete_orders.unlink()
        print("sale_sale_orders", delete_orders)

    @api.model
    def show_sale_order_form(self, order_id):
        print("oder_id", order_id)
        action = {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'views': [[False, 'form']],
            'res_id': order_id,

        }
        print("gggggggggggg")
        print('res_id',order_id)
        return action

    @api.model
    def update_client_order_ref(self, order_id, new_client_order_ref):
        print('rrrrrrrrrrr')
        order = self.env['sale.order'].browse(order_id)
        print('order',order)
        if order:
            order.write({'client_order_ref': new_client_order_ref})
            return True
        return False

