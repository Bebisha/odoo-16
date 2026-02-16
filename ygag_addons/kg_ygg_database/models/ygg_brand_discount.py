from odoo import api, fields, models


class YggBrandDiscount(models.Model):
    _name = 'ygg.brand.discount'
    _rec_name = 'brand_id'
    _description = 'YGG Brand Discount'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    db_name = fields.Char("Database name")
    corporate_id = fields.Many2one('res.partner', string="Corporate", domain="[('customer_rank', '>', 0)]")
    brand_id = fields.Many2one('product.product', )
    discount_fixed = fields.Float("Discount Fixed")
    discount_percentage = fields.Float("Discount %")
    created_on = fields.Datetime('Date Added')


