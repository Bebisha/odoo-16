from odoo import api, fields, models, _
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class HRInsurance(models.Model):
    _name = 'hr.insurance'
    _description = 'HR Insurance'
    _rec_name = 'employee_id'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True,
                       default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    contract_id = fields.Many2one('hr.contract', string="Contract", related='employee_id.contract_id')
    notes = fields.Html(string="Description")
    sum_insured = fields.Float(string="Sum Insured", required=True, help="Insured sum")
    policy_coverage = fields.Selection([('monthly', 'Monthly'), ('yearly', 'Yearly')],
                                       required=True, default='monthly',
                                       string='Policy Coverage', help="During of the policy")
    date_from = fields.Date(string='Date From',
                            default=fields.Date.today(), help="Start date", required=True)
    date_to = fields.Date(string='Date To', help="End date", required=True
                          )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submit', 'Submitted'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled')],
        default='draft', tracking=True)
    insurance_lines_ids = fields.One2many('hr.insurance.line', 'insurance_id', string="Insurance Line", index=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    def request_insurance(self):
        """ Action for Requesting Insurance"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.insurance_lines_ids.unlink()
            date_start = rec.date_from
            duration = (rec.date_to).month - (rec.date_from).month
            amount = rec.sum_insured / duration
            rec.state = 'submit'
            for i in range(1, duration + 1):
                self.env['hr.insurance.line'].create({
                    'date': date_start,
                    'amount': amount,
                    'employee_id': rec.employee_id.id,
                    'insurance_id': rec.id})
                date_start = date_start + relativedelta(months=1)

    def cancel_insurance(self):
        """ Action for cancelling Insurance"""
        for rec in self:
            rec.state = 'cancel'

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.insurance')
        return super(HRInsurance, self).create(vals_list)


class InsuranceLine(models.Model):
    _name = 'hr.insurance.line'
    _description = 'Insurance Line'

    date = fields.Date(string="Payment Date", required=True, help="Date of the payment")
    employee_id = fields.Many2one('hr.employee', string="Employee", help="Employee")
    amount = fields.Float(string="Amount", required=True, help="Amount")
    paid = fields.Boolean(string="Paid", help="Paid")
    insurance_id = fields.Many2one('hr.insurance', string="Insurance Ref.", help="Insurance")
    payslip_id = fields.Many2one('hr.payslip', string="Payslip Ref.", help="Payslip")
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
