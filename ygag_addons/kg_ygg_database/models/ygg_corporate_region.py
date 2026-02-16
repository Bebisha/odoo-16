from odoo import fields, models, _


class YggCorporateRegion(models.Model):
    _name = 'ygg.corporate.region'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Corporate Region'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    date_added = fields.Datetime("Date Added")
    date_modified = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    name = fields.Char("Name")
    code = fields.Char("Code")
    company_id = fields.Many2one('res.company', string="Company")

