from odoo import models, fields, _
from datetime import date, datetime, time
from odoo.exceptions import ValidationError


class PayrollTransactionWizard(models.TransientModel):
    _name = 'payroll.transaction.wizard'
    _description = 'Payroll Transaction Wizard'

    pt_id = fields.Many2one('payroll.transaction', "Payroll Transaction")
    current_effective_date = fields.Date(string="Existing Date")
    new_date = fields.Date(string="New Date", required=True)

    def change_eff_date(self):
        if self.pt_id.payslip_id:
            raise ValidationError(_("Payslip (%s) already Generated for This Payroll Transaction %s.") % (
                self.pt_id.payslip_id.display_name, self.pt_id.name))
        payslips = self.pt_id.employee_id.slip_ids.sorted(lambda slip: slip.date_to, reverse=True)
        if payslips:
            last_payslip = payslips[:1]
            effective_date = self.new_date
            if isinstance(effective_date, str):
                effective_date = datetime.strptime(effective_date, "%Y-%m-%d").date()
            if last_payslip.state in ['done', 'paid'] and effective_date <= last_payslip.date_to:
                raise ValidationError(
                    _("Payslip '%s' already exists for '%s' within the effective date range '%s to %s'.") % (
                        last_payslip.number, self.pt_id.employee_id.name, str(last_payslip.date_from),
                        str(last_payslip.date_to)))
        self.pt_id.effective_date = self.new_date
