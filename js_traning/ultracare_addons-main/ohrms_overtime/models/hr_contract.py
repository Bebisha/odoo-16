from odoo import models, fields


class HrContractOvertime(models.Model):
    _inherit = 'hr.contract'

    over_hour = fields.Monetary('Hour Wage')
    over_day = fields.Monetary('Day Wage')
    basic_salary = fields.Monetary("Basic Salary")
    hardship_allowance = fields.Monetary("Hardship Allowance")
    tele_allowance = fields.Monetary("Telephone Allowance")
