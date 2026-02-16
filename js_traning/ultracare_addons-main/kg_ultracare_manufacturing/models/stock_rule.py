
from odoo import models


class KGInheritStockRule(models.Model):
    _inherit = 'stock.rule'

    def _get_stock_move_values(self, product_id, product_qty, product_uom, location_id, name, origin, company_id, values):
        move_values = super()._get_stock_move_values(product_id, product_qty, product_uom, location_id, name, origin, company_id, values)
        sale_order_line_id = self.env['sale.order.line'].search([('id','=',values['sale_line_id'])])
        for line in sale_order_line_id:
            move_values['alternate_description'] = line.alternate_description
        return move_values