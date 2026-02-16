from odoo import models, fields,api

class ProductCategory(models.Model):
    _inherit = "product.category"


    brand_name = fields.Many2one("brand.code", string=" Brand Code")

