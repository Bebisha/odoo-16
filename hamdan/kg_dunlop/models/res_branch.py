from odoo import fields, models


class ResBranch(models.Model):
    _inherit = 'res.branch'

    branch_ids = fields.One2many('res.branch.line', 'branch_line_id', string='Branch Line')
