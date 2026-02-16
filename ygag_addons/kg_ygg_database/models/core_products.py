from odoo import api, fields, models, _
import logging
logger = logging.getLogger(__name__)


class CoreProducts(models.Model):
    _name = 'core.products'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Core Product'

    ygg_record_id = fields.Integer('Record ID', copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    name = fields.Char('Name', required=True)
    code = fields.Char('Code', required=True)
