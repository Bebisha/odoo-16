from odoo import api, fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    def _get_branch_domain(self):
        """methode to get branch domain"""
        company = self.env.company
        branch_ids = self.env.user.branch_ids
        branch = branch_ids.filtered(
            lambda branch: branch.company_id == company)
        return [('id', 'in', branch.ids)]

    branch_id = fields.Many2one('res.branch', string='Branch',
                                domain=_get_branch_domain)
    reminder_recipients = fields.Many2many('res.users',  string='POS Reminder Recipients')
