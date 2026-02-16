from odoo import _, api, fields, models
from datetime import datetime

from odoo.exceptions import ValidationError


class ProductProduct(models.Model):
    _name = 'penalty.product'
    _rec_name = 'name'

    name = fields.Char('Name', required=True)
    product_id = fields.Many2one('product.product')
    amount = fields.Float('Amount')
    years = fields.Integer('Year')

    @api.model
    def create(self, vals):
        if 'years' in vals:
            existing_product = self.search([('years', '=', vals['years'])])
            if existing_product:
                raise ValidationError("A product with the same years value already exists.")

        return super(ProductProduct, self).create(vals)

    def write(self, vals):
        if 'years' in vals:
            existing_product = self.search([('years', '=', vals['years'])])
            if existing_product:
                raise ValidationError("A product with the same years value already exists.")

        return super(ProductProduct, self).write(vals)
