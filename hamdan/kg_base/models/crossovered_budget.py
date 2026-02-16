from odoo import fields, models
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class CrossoveredBudget(models.Model):
    _name = 'crossovered.budget'
    _inherit = ['approval.mixin', 'crossovered.budget']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    is_button_clicked = fields.Boolean(string='Is Button Clicked')

    def request(self):
        res = super(CrossoveredBudget, self).request()
        self.is_button_clicked = True
        return res

    def approve(self):
        res = super(CrossoveredBudget, self).approve()
        approval_budget_level = self.approval_id.approval_lines
        if approval_budget_level:
            if self.is_done:
                self.action_budget_confirm()
        else:
            if self.is_done:
                self.action_budget_confirm()

        return res
