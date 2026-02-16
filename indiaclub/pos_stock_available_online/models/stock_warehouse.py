from odoo import models,fields,api

class ProductProduct(models.Model):
    _inherit = 'product.product'

    available_qty = fields.Float(string='Available Quantity')


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    def _prepare_vals_for_pos(self, product):
        """
        Prepare warehouse info data to send a POS
        """
        self.ensure_one()
        open_sessions = self.env['pos.session'].search([
            ("state", "=", "opened"),
            ("picking_ids", "=", False)
        ])
        #  Updating the qty real time considering orders from open sessions
        pending_qty = sum(self.env['pos.order.line'].search(
            [('product_id', '=', product.id), ('order_id', 'in', open_sessions.order_ids.ids)]).mapped('qty'))
        available_qty = product.with_context(warehouse=self.id).immediately_usable_qty - pending_qty
        product.write({'available_qty': available_qty})
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "quantity": available_qty,
            "product_id": product.id,
        }
