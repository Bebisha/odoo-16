from odoo import models, fields, api


class KGProductBrand(models.Model):
    """Product Brand"""
    _name = 'product.brand'

    name = fields.Char("Name")
    code = fields.Char("Code")


class KGProductTemplate(models.Model):
    """inherited product"""
    _inherit = 'product.template'

    prev_sys_id = fields.Char("Product ID form Prev System")
    brand_id = fields.Many2one("product.brand", string="Brand")
    origin_id = fields.Many2one('res.country', string="Origin", tracking=True)
