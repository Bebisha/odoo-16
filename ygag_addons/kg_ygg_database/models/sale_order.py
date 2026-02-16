from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    ygg_sale_order_id = fields.Many2one('ygg.orders.order', string="YGG Sale Order")
    legacy_sale_order_id = fields.Many2one('ygg.legacy.order', string="Legacy Sale Order")





