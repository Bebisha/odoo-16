from odoo import api, fields, models, _


class YgagGiftType(models.Model):
    _name = 'ygag.gift.type'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _description = 'Gift Type'

    name = fields.Char("Name", required=True)
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    db_name = fields.Char("Database name")

