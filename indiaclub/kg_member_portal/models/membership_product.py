from odoo import _, api, fields, models
from datetime import datetime


class MembershipProduct(models.Model):
    _name = 'member.product'
    _description = 'Membership Products'
    _rec_name = 'partner_id'

    partner_id = fields.Many2one('res.partner', required=True)
    product_id = fields.Many2one('product.product',required=True)
    currency_id = fields.Many2one(related='product_id.currency_id')
    is_required_in_portal = fields.Boolean('Required in Portal', default=False)
    price_unit = fields.Monetary('Price')
