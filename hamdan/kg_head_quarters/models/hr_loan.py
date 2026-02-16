from email.policy import default
from time import perf_counter

from odoo import fields, models, api, tools, _
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
import babel
from datetime import date, datetime, time


class HRLoan(models.Model):
    _name = 'hr.loan'
    _description = 'Loan Request'
    _inherit = ['approval.mixin', 'mail.thread']
    # _rec_name = 'employee_id'

    name = fields.Char(string="Loan Name", default="New", readonly=True, help="Name of the loan")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True, )
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string="Description")
    loan_amount = fields.Float(string="Loan Amount", required=True)
    duration = fields.Integer(string="Duration of Loan(Months)", required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    employee_account_id = fields.Many2one('account.account',tracking=True, string="Credit Account", related='company_id.loan_cr_account_id')
    debit_account_id = fields.Many2one('account.account',tracking=True, string="Debit Account", related='company_id.loan_deb_account_id'
                                       )
    journal_id = fields.Many2one('account.journal', string="Journal",tracking=True, related='company_id.loan_journal_id')
    approved_id = fields.Many2one('res.users', string="Approved by")
    recommended_by_id = fields.Many2one('hr.employee', string="Recommended by")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Validate'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    payment_start_date = fields.Date(string="Deduction Start Date", required=True)
    request_date = fields.Date(string="Request Date", default=fields.Date.today())
    total_amount = fields.Float(string="Total Amount", store=True, readonly=True, compute='_compute_loan_amount',
                                help="Total loan amount")
    balance_amount = fields.Float(string="Balance Amount", store=True, compute='_compute_loan_amount',
                                  help="Balance amount")
    total_paid_amount = fields.Float(string="Total Paid Amount", store=True, compute='_compute_loan_amount',
                                     help="Total paid amount")
    loan_lines = fields.One2many('hr.loan.line', 'loan_id', string="Loan Line", index=True, ondelete='cascade')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    remarks = fields.Char(string="Remarks", required=True)
    approved_amount = fields.Float(string="Approved Amount")
    purpose_loan = fields.Char('Purpose of Loan')
    revised_amount = fields.Float(string="Revised Amount")
    revised_reason = fields.Char('Revised Reason')
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    move_id = fields.Many2one('account.move', 'Journal Entry')

    # salary_rule_id = fields.Many2one('hr.salary.rule', string="Salary Rule", required=True)

    # contract_id = fields.Many2one('hr.contract', string="Contract", required=True,
    #                               domain="[('employee_id', '=', employee_id)]")

    # @api.onchange('salary_rule_id')
    # def onchange_salary_rule_id_domain(self):
    #     return {
    #         'domain': {
    #             'salary_rule_id': [
    #                 ('category_id.code', '=', 'DED')
    #             ]
    #         }
    #     }
    # @api.depends('employee_id')
    # def _compute_accounts(self):
    #     for rec in self:
    #         loan_cred_acc_id = self.env['ir.config_parameter'].sudo().get_param(
    #             'kg_head_quarters.loan_cr_account_id')
    #         rec.employee_account_id = int(loan_cred_acc_id) if loan_cred_acc_id else False
    # 
    #         loan_deb_acc_id = self.env['ir.config_parameter'].sudo().get_param(
    #             'kg_head_quarters.loan_deb_account_id')
    #         rec.debit_account_id = int(loan_deb_acc_id) if loan_deb_acc_id else False
    # 
    #         loan_journal_acc_id = self.env['ir.config_parameter'].sudo().get_param(
    #             'kg_head_quarters.loan_journal_id')
    #         rec.journal_id = int(loan_journal_acc_id) if loan_journal_acc_id else False

    def check_gm_group(self):
        res = []
        for rec in self:
            if rec.company_id:
                gm = self.env.ref('kg_base.hamdan_group_gm')
                count = 0
                for user in gm.users:
                    if user.company_id.id == self.company_id.id:
                        count += 1
                        if count == 1:
                            res.append(user)
                            return res

    loan_type_id = fields.Many2one('loan.type', string="Loan Type")

    @api.model_create_multi
    def create(self, values):
        loan_count = self.env['hr.loan'].search_count(
            [('employee_id', '=', values[0].get('employee_id')), ('state', '=', 'approve'),
             ('balance_amount', '!=', 0)])
        if loan_count:
            raise ValidationError(_("The employee has already a pending installment"))
        else:
            for value in values:
                value['name'] = self.env['ir.sequence'].get('hr.loan.seq') or ' '
            return super(HRLoan, self).create(values)

    def _compute_loan_amount(self):
        total_paid = 0.0
        for loan in self:
            for line in loan.loan_lines:
                if line.state == 'posted':
                    total_paid += line.amount
            balance_amount = loan.approved_amount - total_paid
            loan.total_amount = loan.approved_amount
            loan.balance_amount = balance_amount
            loan.total_paid_amount = total_paid

    def request_loan(self):
        """ Action for Requesting expense/ Create Installment Lines"""
        for rec in self:
            rec.loan_lines.unlink()
            date_start = datetime.strptime(str(rec.payment_start_date), '%Y-%m-%d')
            if rec.duration == 0:
                raise ValidationError(_("Please add a non zero duration"))
            amount = rec.approved_amount / rec.duration

            for i in range(1, rec.duration + 1):
                self.env['hr.loan.line'].create({
                    'date': date_start,
                    'amount': amount,
                    'employee_id': rec.employee_id.id,
                    'loan_id': rec.id})
                date_start = date_start + relativedelta(months=1)
                rec._compute_loan_amount()
            if not self.env.context.get('from_compute_installments', False):
                rec.state = 'validate'
                rec.state = 'request'

    def cancel_loan(self):
        """ Action for cancelling expense"""
        for rec in self:
            rec.state = 'cancel'
            rec.is_req_for_approval = False
            for payroll in rec.loan_lines:
                payroll.payroll_transaction_id.state = 'cancel'

    def approve_loan(self):
        """ Action for approving the expense Request"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            if rec.company_id.allow_probation_benefits:
                states = ['open', 'probation']
            else:
                states = ['open']
            contract_obj = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)
            if not contract_obj:
                raise UserError(_("You must Define a contract for employee"))
            else:
                if not self.employee_account_id or not self.debit_account_id or not self.journal_id:
                    raise UserError(_("You must enter Debit account & Credit account and journal to approve"))
            timenow = date.today()
            # for loan in self:
            # amount = loan.loan_amount
            amount = rec.approved_amount
            loan_name = rec.employee_id.name
            reference = rec.name + 'Disbursement'
            journal_id = rec.journal_id.id
            debit_account_id = rec.debit_account_id.id
            credit_account_id = rec.employee_account_id.id
            debit_vals = {
                'name': loan_name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,
                'loan_id': rec.id,
            }
            credit_vals = {
                'name': loan_name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,
                'loan_id': rec.id,
            }
            vals = {
                'name': 'Loan For' + ' ' + loan_name,
                'narration': loan_name,
                'ref': reference,
                'journal_id': journal_id,
                'date': timenow,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }
            move = self.env['account.move'].create(vals)
            rec.move_id = move.id
            rec.write({'state': 'approve'})
            # Creating record in payroll transaction for corresponding date
            loan_salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.loan_salary_rule_id')
            if not loan_salary_rule_id:
                raise ValidationError(_("Please configure a Salary Rule for Loans in the settings."))
            for installment in rec.loan_lines:
                vals = {
                    'employee_id': rec.employee_id.id,
                    'salary_rule_id': int(loan_salary_rule_id),
                    'amount': installment.amount,
                    'date': date.today(),
                    'effective_date': installment.date,
                    'notes': rec.remarks,
                    # 'contract_id': rec.contract_id.id,
                    'state': 'approve',
                    'loan_line_id': installment.id,
                    'ref': self.name

                }
                payroll_transaction = self.env['payroll.transaction'].create(vals)
                installment.payroll_transaction_id = payroll_transaction.id

        return True

    def reject_account_manager(self):
        """ Action for rejecting expense"""
        for rec in self:
            rec.state = 'reject'

    def reject_loan(self):
        """ Action for rejecting expense"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

    def pause_loan(self):
        loan_lines = self.loan_lines.filtered(lambda x: x.state == 'draft')
        loan_line_lst = []
        for line in loan_lines:
            loan_line_lst.append((0, 0, {
                'date': line.date,
                'amount': line.amount,
                'employee_id': line.employee_id.id,
                'currency_id': line.currency_id.id,
                'state': line.state,
                'installment_id': line.id,
            }))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Pause Loan',
            'view_mode': 'form',
            'res_model': 'pause.loan',
            'target': 'new',
            'context': {
                'default_rf_loan_id': self.id,
                'default_pause_loan_line_ids': loan_line_lst,
            }
        }

    def request(self):
        res = super(HRLoan, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.request_loan()
        return res

    def approve(self):
        res = super(HRLoan, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.approve_loan()
        return res

    def compute_installments(self):
        self.with_context(from_compute_installments=True).request_loan()

    # @api.model
    # def default_get(self, flds):
    #     result = super(HRLoan, self).default_get(flds)
    #     result['salary_rule_id'] = self.env.ref('kg_head_quarters.hr_rule_loan').id
    #     return result


class InstallmentLine(models.Model):
    _name = "hr.loan.line"
    _description = "Installment Line"

    date = fields.Date(string="Payment Date", required=True, help="Date of the payment")
    employee_id = fields.Many2one('hr.employee', string="Employee", help="Employee")
    amount = fields.Float(string="Amount", required=True, help="Amount")
    paid = fields.Boolean(string="Paid", help="Paid", compute='compute_paid')
    loan_id = fields.Many2one('hr.loan', string="Loan Ref.", help="Loan")
    payslip_id = fields.Many2one('hr.payslip', string="Payslip Ref.", help="Payslip")
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    move_id = fields.Many2one('account.move', string='Journal Entry')
    # state = fields.Selection(string='Status', related='move_id.state')
    state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('cancel', 'Rescheduled')],
                             default='draft', string='Status', compute='_compute_state')

    reason = fields.Char("Reason")
    payroll_transaction_id = fields.Many2one('payroll.transaction', string="Payroll Transaction", ondelete='cascade')
    is_canceled = fields.Boolean(default=False)

    @api.depends('payroll_transaction_id.payslip_id.state', 'is_canceled')
    def _compute_state(self):
        for rec in self:
            # rec.state = 'draft'
            if not rec.payroll_transaction_id or rec.payroll_transaction_id.payslip_id.state not in ['done', 'paid']:
                rec.state = 'draft'
            if rec.is_canceled:
                rec.state = 'cancel'
            if rec.payroll_transaction_id.payslip_id.state in ['done', 'paid']:
                rec.state = 'posted'

    def action_paid_amount(self, month):
        """This create the account move line for payment of each installment.
            """
        timenow = date.today()

        for line in self:
            if line.loan_id.state != 'approve':
                raise UserError("Loan Request must be approved")
            amount = line.amount
            loan_name = line.employee_id.name
            reference = line.loan_id.name
            journal_id = line.loan_id.journal_id.id
            debit_account_id = line.loan_id.debit_account_id.id
            credit_account_id = line.loan_id.employee_account_id.id
            name = 'LOAN/' + ' ' + loan_name + '/' + month
            debit_vals = {
                'name': loan_name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,
            }
            credit_vals = {
                'name': loan_name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,
            }

            vals = {
                'name': name,
                'narration': loan_name,
                'ref': reference,
                'journal_id': journal_id,
                'date': timenow,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }

            move = self.env['account.move'].create(vals)
            line.move_id = move.id
        return True

    @api.depends('state')
    def compute_paid(self):
        for line in self:
            line.paid = False
            if line.move_id.state == 'posted':
                line.paid = True
            line.loan_id._compute_loan_amount()


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    loan_id = fields.Many2one('hr.loan', 'Loan Id')
    salary_payment_id = fields.Many2one('salary.payment', 'Salary Payment')


class HrPayslipInherited(models.Model):
    _inherit = 'hr.payslip'

    # def action_payslip_done(self):
    #     for rec in self:
    #         for line in rec.input_line_ids:
    #             date_from = rec.date_from
    #             tym = datetime.combine(fields.Date.from_string(date_from), time.min)
    #             locale = self.env.context.get('lang') or 'en_US'
    #             month = tools.ustr(babel.dates.format_date(date=tym, format='MMMM-y', locale=locale))
    #             if line.loan_line_id:
    #                 line.loan_line_id.action_paid_amount(month)
    #     return super(HrPayslipInherited, self).action_payslip_done()

    # def action_payslip_paid(self):
    #     res = super(HrPayslipInherited, self).action_payslip_paid()
    #     for rec in self:
    #         for i in rec.line_ids.filtered(lambda x:x.payroll_transaction_id.id != False):
    #             i.payroll_transaction_id.
    #     return res


# class ReviseLoanReason(models.TransientModel):
#     _name = 'revise.loan.reason'
#     _description = 'Revise Loan Reason'
#
#     revised_amount = fields.Float(string="Revised Amount", required=True)
#     revised_reason = fields.Char('Revised Reason', required=True)
#
#     def action_revise_reason(self):
#         loan_id = self.env['hr.loan'].browse(self._context.get('active_id'))
#         loan_line_ids = loan_id.loan_lines.filtered(lambda x: x.state != 'posted')
#         total_amt = sum(loan_line_ids.mapped('amount'))
#         date_start = loan_line_ids.mapped('date')[0]
#         if not self.revised_amount:
#             raise ValidationError(_("Please put a Positive Value"))
#         duration = int(round(total_amt / self.revised_amount))
#
#         loan_id.write({
#             'loan_lines': [(2, line.id, 0) for line in loan_line_ids]
#         })
#
#         total_revise = 0
#         for i in range(1, duration + 1):
#             amount = self.revised_amount if i != duration else total_amt - total_revise
#             self.env['hr.loan.line'].create({
#                 'date': date_start + relativedelta(months=i - 1),
#                 'amount': amount,
#                 'employee_id': loan_id.employee_id.id,
#                 'loan_id': loan_id.id
#             })
#             total_revise += amount
#         loan_id.write({
#             'revised_amount': self.revised_amount,
#             'revised_reason': self.revised_reason,
#         })


class PauseLoan(models.TransientModel):
    _name = 'pause.loan'
    _description = 'Pause Loan'

    name = fields.Char(string="Name")
    reason = fields.Char("Reason")
    rf_loan_id = fields.Many2one('hr.loan', string="Loan", readonly=True)
    pause_loan_line_ids = fields.One2many('pause.loan.line', 'pause_loan_id', string="Loan")
    type = fields.Selection([('reschedule', 'Reschedule'), ('revise', 'Revise')], string="Type", default='reschedule')
    revised_amount = fields.Float(string="Revised Amount")
    revised_reason = fields.Char('Revised Reason')

    def save_pause_loan_data(self):
        last_date = self.rf_loan_id.loan_lines[-1].date
        date_start = last_date + relativedelta(months=1)
        loan_salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
            'kg_head_quarters.loan_salary_rule_id')
        if not loan_salary_rule_id:
            raise ValidationError(_("Please configure a Salary Rule for Loans in the settings."))

        for i in self.pause_loan_line_ids.filtered(lambda x: x.is_pause == True):
            # i.installment_id.state = 'cancel'
            i.installment_id.is_canceled = True
            i.installment_id.payroll_transaction_id.state = 'cancel'
            i.installment_id.reason = self.reason
            loan_line = self.env['hr.loan.line'].create({
                'date': date_start,
                'amount': i.installment_id.amount,
                'employee_id': i.employee_id.id,
                'loan_id': self.rf_loan_id.id,
            })
            date_start = date_start + relativedelta(months=1)
            self.rf_loan_id._compute_loan_amount()
            vals = {
                'employee_id': self.rf_loan_id.employee_id.id,
                'salary_rule_id': int(loan_salary_rule_id),
                'amount': loan_line.amount,
                'date': date.today(),
                'effective_date': date_start,
                'notes': self.rf_loan_id.remarks,
                'state': 'approve',
                'loan_line_id': loan_line.id,
                'ref': self.rf_loan_id.name
            }
            payroll_transaction = self.env['payroll.transaction'].create(vals)
            loan_line.payroll_transaction_id = payroll_transaction.id

    def action_revise_reason(self):
        loan_id = self.env['hr.loan'].browse(self._context.get('active_id'))
        loan_line_ids = loan_id.loan_lines.filtered(lambda x: x.state != 'posted')
        total_amt = sum(loan_line_ids.mapped('amount'))
        date_start = loan_line_ids.mapped('date')[0]
        if not self.revised_amount:
            raise ValidationError(_("Please put a Positive Value"))
        duration = int(round(total_amt / self.revised_amount))

        loan_id.write({
            'loan_lines': [(2, line.id, 0) for line in loan_line_ids]
        })

        total_revise = 0
        for i in range(1, duration + 1):
            amount = self.revised_amount if i != duration else total_amt - total_revise
            self.env['hr.loan.line'].create({
                'date': date_start + relativedelta(months=i - 1),
                'amount': amount,
                'employee_id': loan_id.employee_id.id,
                'loan_id': loan_id.id
            })
            total_revise += amount
        loan_id.write({
            'revised_amount': self.revised_amount,
            'revised_reason': self.revised_reason,
        })


class PauseLoanLine(models.TransientModel):
    _name = 'pause.loan.line'
    _description = 'Pause Loan line'

    name = fields.Char()
    pause_loan_id = fields.Many2one('pause.loan')
    date = fields.Date(string="Payment Date", readonly=True, help="Date of the payment")
    amount = fields.Float(string="Amount", readonly=True, help="Amount")
    # company_id = fields.Many2one('res.company', related='employee_id.company_id')
    currency_id = fields.Many2one('res.currency', string='Currency', help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    state = fields.Selection([('draft', 'Draft'), ('cancel', 'Rescheduled'), ('posted', 'Posted')], string='Status',
                             default='draft')
    employee_id = fields.Many2one('hr.employee', string='Employee')
    is_pause = fields.Boolean(default=False, string="Installments To Pause")
    installment_id = fields.Many2one('hr.loan.line')
    reason = fields.Char("Reason")


class HrPayslipLine(models.Model):
    _inherit = 'hr.payslip.line'
    _description = 'Payslip Line'

    payroll_transaction_id = fields.Many2one('payroll.transaction', string="Payroll Transaction")
