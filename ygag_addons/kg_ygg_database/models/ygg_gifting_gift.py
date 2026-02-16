from odoo import api, fields, models


class YggGiftTable(models.Model):
    _name = 'ygg.gifting.gift'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'code'
    _description = 'YGG Gifting Gift'

    ygag_gift_id = fields.Many2one('ygg.gift.table', string="Gift ID")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    db_name = fields.Char("Database name")
    code = fields.Char("Code")
    corporate_id = fields.Many2one('res.partner', string="Corporate", domain="[('customer_rank', '>', 0)]")
    amount = fields.Float("Amount")
    vat_amount = fields.Float("Vat Amount")
    date_accepted = fields.Datetime("Date Accepted")
    date_redeemed = fields.Datetime("Date Redeemed")
    amount_in_currency = fields.Float("Amount in Currency")
    brand_id = fields.Many2one('product.product', string="Brand")
    country_id = fields.Many2one('res.country', string="Country")
    gift_type_id = fields.Many2one('ygag.gift.type', string="Gift Type")
    currency_id = fields.Many2one('res.currency', string="Currency")

