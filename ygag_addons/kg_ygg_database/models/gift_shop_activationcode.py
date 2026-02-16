from odoo import fields, models, api, _


class GiftShopActivationCode(models.Model):
    _name = 'gift.shop.activation.code'
    _description = 'Gift Shop Activation Code[corporates_activationcodeorder]'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'title'

    title = fields.Char("Title")
    ygg_record_id = fields.Integer("YGG Record Id", copy=False)
    ygg_db_name = fields.Char("YGG DB Name")
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("DB Name")
    created_by_id = fields.Many2one('res.partner', "Created By")
    brand_id = fields.Many2one('product.product', "Brand ID")
    country_id = fields.Many2one('res.country', "Country")
    currency_id = fields.Many2one('res.currency', "Currency")
    corporate_id = fields.Many2one('res.partner', 'Corporate', domain="[('customer_rank', '>', 0)]")
    corporate_sender_id = fields.Many2one('res.partner', 'Corporate Sender', domain="[('customer_rank', '>', 0)]")
    amount = fields.Monetary("Amount")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.user.company_id)
    quantity_ordered = fields.Integer("Quantity Ordered")
    invoicing_time = fields.Selection([("gift_creation", "Gift Creation"),
                                       ("gift_activation", "Gift Activation"),
                                       ("gift_swap_or_split", "Gift Swap or Split")], "Invoicing Time")
    remark = fields.Char("Remark")
    is_processed = fields.Boolean("Is Processed")
    activation_expiry_date = fields.Datetime("Activation Expiry Date")
    validity_in_months = fields.Integer("Validity In Months")

