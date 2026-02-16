from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    amount = fields.Float('Amount')
    Years = fields.Integer('Years')
