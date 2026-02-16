from odoo import models, fields,api

class ProductInherit(models.Model):
    _inherit = "product.template"


    brand_name = fields.Many2one("brand.code" , string=" Brand Code")

    @api.onchange('categ_id')
    def compute_categ_id(self):
        for rec in self:
            rec.brand_name = rec.categ_id.brand_name