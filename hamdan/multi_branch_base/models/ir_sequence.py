from odoo import api, fields, models, tools, _


class IrSequence(models.Model):
    _inherit = 'ir.sequence'

    branch_id = fields.Many2one('res.branch', string='Branch')
