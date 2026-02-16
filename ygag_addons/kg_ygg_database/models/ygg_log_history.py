from odoo import fields, models, _


class YggLogHistory(models.Model):
    _name = 'ygg.log.history'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Log History'
    _rec_name = 'db_id'
    _order = 'id desc'

    db_id = fields.Many2one('ygg.config', string="Database", readonly=True)
    db_name = fields.Char('DB Name', readonly=True)
    ygg_table_id = fields.Many2one('ygg.table', string="YGG Table", readonly=True)
    fetch_time = fields.Datetime('Fetch Time', readonly=True)
    message = fields.Text('Message', readonly=True)
    status = fields.Selection([('success', 'Success'),
                               ('failed', 'Failed')], string='Status')

