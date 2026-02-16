from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class HrPayrollStructureType(models.Model):
    _inherit = "hr.payroll.structure.type"

    leave_pay_structure = fields.Many2one('hr.payroll.structure', string="Leave Pay Structure")


class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    settlement_id = fields.Many2one('leave.settlement')

    @api.model
    def create(self,vals):
        res = super(HrPayslip, self).create(vals)
        if len(res.settlement_id) == 1:
            res.settlement_id.payslip_id = res.id
            res.settlement_id.state = 'done'
        return res

    def action_payslip_cancel(self):
        if self.settlement_id:
            self.settlement_id.state='confirm'
            self.settlement_id.payslip_id =False
        return super(HrPayslip, self).action_payslip_cancel()

