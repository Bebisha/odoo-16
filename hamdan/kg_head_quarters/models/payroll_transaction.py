from odoo import models, fields, api, _
from odoo.tools.populate import compute
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
import binascii
import tempfile
import xlrd
from datetime import datetime, timedelta


class PayRollTransaction(models.Model):
    _name = 'payroll.transaction'
    _description = 'Payroll transaction'
    _inherit = ['approval.mixin', 'mail.thread']
    # _rec_name = 'employee_id'

    name = fields.Char(string="Name", default='New')
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True)
    salary_heads_id = fields.Many2one('hr.payslip.input.type', string="Salary Head")
    amount = fields.Float(string="Amount", required=True)
    date = fields.Date(string="Date", required=True)
    notes = fields.Text(required=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('reject', 'Rejected'),
         ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    reference = fields.Char(string="Reference")
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 tracking=True)
    payslip_id = fields.Many2one('hr.payslip', 'Payslip', copy=False)
    salary_rule_id = fields.Many2one('hr.salary.rule', required=True, string="Salary Rule")
    allowed_salary_rule_ids = fields.Many2many('hr.salary.rule', compute='_compute_allowed_salary_rule_ids',
                                               string="Allowed Salary Rule")
    ref = fields.Char(string="Reference")

    salary_advance_id = fields.Many2one('hr.salary.advance', string="Salary Advance")
    employee_gratuity_id = fields.Many2one('hr.gratuity', string="Employee Gratuity")
    loan_line_id = fields.Many2one('hr.loan.line', string="Loan Installments")
    loan_id = fields.Many2one('hr.loan', string="Loan", related='loan_line_id.loan_id')
    ot_request_id = fields.Many2one('overtime.request', 'Over Time')
    gsm_id = fields.Many2one('gsm.details', 'GSM')
    air_ticket_id = fields.Many2one('hr.travel.ticket', 'Travel Ticket')
    emp_bonus_id = fields.Many2one('hr.bonus', 'Employee Bonus')
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)
    employee_code = fields.Char(related='employee_id.employee_code', string="Employee Code", store=True, index=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)

    def request(self):
        res = super(PayRollTransaction, self).request()
        for rec in self:
            running_contract = rec.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])
            if not running_contract:
                raise ValidationError(_("The employee does not have a running/probation contract."))
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def approve_pts(self):
        while self.state != 'approve':
            self.approve()

    def approve(self):
        res = super(PayRollTransaction, self).approve()
        for rec in self:
            if rec.is_req_for_approval:
                raise ValidationError(_("Please submit a request for approval before proceeding with approval."))
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.state = 'approve'
        return res

    def cancel_pt(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False

    @api.depends('employee_id')
    def _compute_allowed_salary_rule_ids(self):
        for rec in self:
            rec.allowed_salary_rule_ids = rec.employee_id.mapped('contract_ids.salary_rule_ids.rule_type_id').filtered(
                lambda rule: rule.category_id.code in ['DED', 'ALW'])

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        company = self.env.company
        for vals in vals_list:
            emp_obj = self.env['hr.employee'].browse(vals.get('employee_id'))
            payslips = emp_obj.slip_ids.sorted(lambda slip: slip.date_to, reverse=True)
            if payslips:
                last_payslip = payslips[:1]
                effective_date = vals.get('effective_date')
                if isinstance(effective_date, str):
                    effective_date = datetime.strptime(effective_date, "%Y-%m-%d").date()
                if last_payslip.state in ['done', 'paid'] and effective_date <= last_payslip.date_to:
                    raise ValidationError(
                        _("Payslip '%s' already exists for '%s' within the effective date range '%s to %s'.") % (
                            last_payslip.number, emp_obj.name, str(last_payslip.date_from), str(last_payslip.date_to)))

            if company.real_estate:
                sequence_code = 'payroll.transaction.seq.real'
            elif company.dunlop:
                sequence_code = 'payroll.transaction.seq.dunlop'
            elif company.transport:
                sequence_code = 'payroll.transaction.seq.transport'
            elif company.travel_tourism:
                sequence_code = 'payroll.transaction.seq.travel_tourism'
            elif company.head_quarters:
                sequence_code = 'payroll.transaction.seq.head_quarters'
            else:
                sequence_code = 'payroll.transaction.seq'
            vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code)
        return super(PayRollTransaction, self).create(vals_list)

    def reset_to_draft_pt(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True

    def reject(self):
        res = super(PayRollTransaction, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res

    # def import_pt(self):
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Import Payroll Transaction',
    #         'view_mode': 'form',
    #         'res_model': 'import.payroll.transaction.wizard',
    #         'target': 'new',
    #     }

    def change_effective_date(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Change Effective Date',
            'view_mode': 'form',
            'res_model': 'payroll.transaction.wizard',
            'target': 'new',
            'context':  {'default_pt_id': self.id,
                         'default_current_effective_date' : self.effective_date
                         }
        }


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def action_payslip_done(self):
        result = super(HrPayslip, self).action_payslip_done()
        for payslip in self:
            payroll_transaction = self.env['payroll.transaction'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('effective_date', '>=', payslip.date_from),
                ('effective_date', '<=', payslip.date_to),
                ('payslip_id', '=', False)
            ])
            for payroll in payroll_transaction:
                payroll.payslip_id = payslip.id
        return result

    # def _get_payslip_lines(self):
    #     res = super(HrPayslip, self)._get_payslip_lines()
    #     for rec in self:
    #         salary_rules = self.env['payroll.transaction'].search(
    #             [('employee_id', '=', rec.employee_id.id), ('effective_date', '>=', rec.date_from),
    #              ('effective_date', '<=', rec.date_to), ('payslip_id', '=', False), ('state', '=', 'approve')]).mapped(
    #             'salary_rule_id')
    #         for salary_rule in salary_rules:
    #             amount = sum(self.env['payroll.transaction'].search(
    #                 [('employee_id', '=', rec.employee_id.id), ('effective_date', '>=', rec.date_from),
    #                  ('effective_date', '<=', rec.date_to), ('payslip_id', '=', False), ('state', '=', 'approve'),
    #                  ('salary_rule_id', '=', salary_rule.id)]).mapped('amount'))
    #             rule_data = {}
    #             rule_id = salary_rule.id
    #             rule_data[rule_id] = {
    #                 'sequence': salary_rule.sequence,
    #                 'code': salary_rule.code,
    #                 'name': salary_rule.name,
    #                 'note': '',
    #                 'salary_rule_id': rule_id,
    #                 'contract_id': rec.contract_id.id,
    #                 'employee_id': rec.employee_id.id,
    #                 'amount': amount,
    #                 'quantity': 1.0,
    #                 'rate': 100,
    #                 'slip_id': rec.id,
    #             }
    #             res.extend(rule_data.values())
    #     return res


