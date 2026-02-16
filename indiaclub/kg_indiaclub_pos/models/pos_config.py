from odoo import models, fields


class PosConfig(models.Model):
    _inherit = 'pos.config'

    conf_code = fields.Char(string='Code')
