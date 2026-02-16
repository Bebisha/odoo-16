from odoo import fields, models


class YggContentType(models.Model):
    _name = 'ygg.content.type'
    _rec_name = 'app_label'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Content Type'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    app_label = fields.Char("App Label")
    model = fields.Char("Model")
    db_name = fields.Char("Database Name")
