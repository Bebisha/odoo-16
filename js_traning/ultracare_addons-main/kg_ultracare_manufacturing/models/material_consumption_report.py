from odoo import models, fields, tools


class MaterialConsumption(models.Model):
    _name = "material.consumption.report"
    _description = "Material Consumption Report"

    name = fields.Char(string="Name")
    product_id = fields.Many2one("product.product", string="Product")
    consume_qty = fields.Float(string="Consume Quantity")
    manufacturing_date = fields.Date(string="Date of manufacturing")
    product_category = fields.Many2one("product.category", related='product_id.categ_id', string="Product Category",
                                       store=True)


