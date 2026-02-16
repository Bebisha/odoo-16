from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # lot_id = fields.Many2one(
    #     'stock.lot', string='Lot/Serial Number',
    #     domain="[('product_id','=',product_id)]")
