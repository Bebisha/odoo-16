from odoo import fields, models, api, _


class HRSalaryRuleCategory(models.Model):
    _inherit = "hr.salary.rule.category"

    rule_category = fields.Selection([('allowance', 'Allowance'), ('deduction', 'Deduction')],
                                     string='Rule Category')
