from email.policy import default

from odoo import fields, models, api, tools, _
from odoo.exceptions import ValidationError, UserError
from datetime import date, datetime, time
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from dateutil.relativedelta import relativedelta


class SalaryAdvance(models.Model):
    _name = 'hr.salary.advance'
    _description = 'Salary Advance'
    _rec_id = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string="Advance Name", default=lambda self: 'ADV/', readonly=True,
                       help="Sequence of the Advance")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string="Description")
    adv_amount = fields.Monetary(string="Advance Amount")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    employee_account_id = fields.Many2one('account.account', string="Credit Account", compute='_compute_accounts',
                                          tracking=True, store=True, )
    debit_account_id = fields.Many2one('account.account', string="Debit Account", compute='_compute_accounts',
                                       tracking=True, store=True)
    journal_id = fields.Many2one('account.journal', string="Journal", compute='_compute_accounts', tracking=True,
                                 store=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Validate'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    request_date = fields.Date(string="Request Date", default=fields.Date.today())
    # salary_rule_id = fields.Many2one('hr.salary.rule', string="Salary Rule", required=True)
    remarks = fields.Char("Remarks", required=True)
    type = fields.Selection([('advance', 'Advance'), ('leave_salary', 'Leave Salary')], string="Type", required=True)
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    is_user_approved = fields.Boolean(copy=False, default=False)
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 Tracking=True)
    payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction', ondelete='cascade')
    refund_payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction Adv Refund',
                                                    ondelete='cascade')
    recovery_date = fields.Date(string="Recovery Date", Tracking=True)
    return_date = fields.Date(string="Return Date", Tracking=True, default=fields.Date.today(), )
    no_of_months = fields.Float(string="No. of Months", default=1)
    leave_salary_month_ids = fields.One2many('leave.salary.months', 'advance_id',
                                             compute='compute_leave_salary_month_ids', store=True)
    move_id = fields.Many2one('account.move', 'Journal Entry')

    @api.depends('type', 'no_of_months', 'return_date')
    def compute_leave_salary_month_ids(self):
        for rec in self:
            rec.leave_salary_month_ids = [(5, 0, 0)]
            months = []
            if rec.type == 'leave_salary' and rec.return_date:
                r_dates = rec.return_date
                for m in range(int(rec.no_of_months)):
                    months.append((0, 0, {
                        'date': r_dates,
                        'amount': rec.adv_amount / rec.no_of_months
                    }))
                    r_dates = r_dates + relativedelta(months=1)

            rec.leave_salary_month_ids = months

    @api.depends('employee_id')
    def _compute_accounts(self):
        for rec in self:
            adv_cred_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.adv_cr_account_id')
            rec.employee_account_id = int(adv_cred_acc_id) if adv_cred_acc_id else False

            adv_deb_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.adv_deb_account_id')
            rec.debit_account_id = int(adv_deb_acc_id) if adv_deb_acc_id else False

            adv_journal_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.adv_journal_id')
            rec.journal_id = int(adv_journal_acc_id) if adv_journal_acc_id else False

    # @api.onchange('salary_rule_id')
    # def onchange_salary_rule_id_domain(self):
    #     return {
    #         'domain': {
    #             'salary_rule_id': [
    #                 ('category_id.code', '=', 'DED')
    #             ]
    #         }
    #     }

    # @api.model
    # def default_get(self, flds):
    #     result = super(SalaryAdvance, self).default_get(flds)
    #     result['salary_rule_id'] = self.env.ref('kg_head_quarters.hr_payslip_rule_advance').id
    #     return result

    @api.constrains('employee_id', 'adv_amount', 'type')
    def check_employee_wage(self):
        contract_obj = self.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])[:1]
        if not contract_obj:
            raise UserError(_("You must Define a contract for employee"))
        if self.type == 'advance' and contract_obj.wage < self.adv_amount:
            raise UserError(_("You cannot request for a amount greater than your wage"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].get('salary.advance.seq') or ' '
        return super(SalaryAdvance, self).create(vals_list)

    def request_adv(self):
        """ Action for Requesting Salary Advance"""
        for rec in self:
            rec.state = 'request'

    def cancel_adv(self):
        """ Action for cancelling expense"""
        for rec in self:
            rec.state = 'cancel'

    def approve_adv(self):
        """ Action for approving the expense Request"""
        for rec in self:
            emp_obj = self.env['hr.employee']
            address = emp_obj.browse([self.employee_id.id]).address_home_id
            if not address.id:
                raise UserError(
                    'Define home address for the employee. i.e address under private information of the employee.')
            salary_advance_search = self.search(
                [('employee_id', '=', self.employee_id.id), ('id', '!=', self.id),
                 ('state', '=', 'approve'), ('type', '=', self.type)])
            current_month = datetime.strptime(str(self.request_date),
                                              '%Y-%m-%d').date().month
            for each_advance in salary_advance_search:
                existing_month = datetime.strptime(str(each_advance.request_date),
                                                   '%Y-%m-%d').date().month
                if current_month == existing_month:
                    raise UserError('Advance can be requested once in a month')
            if rec.company_id.allow_probation_benefits:
                states = ['open', 'probation']
            else:
                states = ['open']
            contract_obj = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)
            if not contract_obj:
                raise UserError('Define a contract for the employee')

            struct_id = contract_obj.structure_type_id.default_struct_id
            adv = self.adv_amount
            amt = contract_obj.wage * self.no_of_months
            if adv > amt:
                raise UserError('Advance amount is greater than allotted')
            # payslip_obj = self.env['hr.payslip'].search(
            #     [('employee_id', '=', self.employee_id.id),
            #      ('state', 'in', ['done','paid']), ('date_from', '<=', self.recovery_date),
            #      ('date_to', '>=', self.recovery_date)])
            # if payslip_obj:
            #     raise UserError("This month salary already calculated")
            payslip_obj = rec.employee_id.slip_ids.filtered(
                lambda x: x.state in ['done', 'paid'] and x.date_to.month == int(
                    rec.recovery_date.month) and x.date_to.year == int(rec.recovery_date.year))
            if payslip_obj:
                raise UserError("This month salary already calculated")

            for slip in self.env['hr.payslip'].search(
                    [('employee_id', '=', self.employee_id.id)]):
                slip_moth = datetime.strptime(str(slip.date_from),
                                              '%Y-%m-%d').date().month
                if current_month == slip_moth + 1:
                    slip_day = datetime.strptime(str(slip.date_from),
                                                 '%Y-%m-%d').date().day
                    current_day = datetime.strptime(str(date.today()),
                                                    '%Y-%m-%d').date().day
                    if current_day - slip_day < struct_id.advance_date:
                        raise ValidationError(
                            _('Request can be done after "%s" Days From prevoius month salary') % struct_id.advance_date)
            rec.state = 'validate'

    def approve_account_manager(self):
        """ Action for approving the expense Request"""
        for rec in self:
            if rec.company_id.allow_probation_benefits:
                states = ['open', 'probation']
            else:
                states = ['open']
            contract_obj = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)
            if not contract_obj:
                raise UserError(_("You must Define a contract for employee"))
            else:
                if rec.type == 'leave_salary':
                    if not self.employee_account_id or not self.debit_account_id or not self.journal_id:
                        raise UserError(_("You must enter Debit account & Credit account and journal to approve"))
            timenow = date.today()
            # for adv in self:
            # if rec.type == 'leave_salary':
            amount = rec.adv_amount
            adv_name = rec.employee_id.name
            reference = rec.name
            journal_id = rec.journal_id.id
            debit_account_id = rec.debit_account_id.id
            credit_account_id = rec.employee_account_id.id
            debit_vals = {
                'name': adv_name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,
            }
            credit_vals = {
                'name': adv_name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,

            }
            vals = {
                'name': 'Advance For' + ' ' + adv_name,
                'narration': adv_name,
                'ref': reference,
                'journal_id': journal_id,
                'date': timenow,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }
            move = self.env['account.move'].create(vals)
            rec.move_id = move.id
            rec.write({'state': 'approve'})

            # Creating record in payroll transaction for corresponding date
            if rec.type == 'advance':
                advance = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.advance_salary_rule_id')
                if not advance or advance == '0':
                    raise ValidationError(_("Please configure a Salary Rule for Advance Salary in the settings."))

                sal_advance_ret = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.adv_sal_rule_refund_id')
                if not sal_advance_ret or sal_advance_ret == '0':
                    raise ValidationError(_("Please configure a Rule for Advance Salary Refund in the settings."))

            else:
                advance = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.leave_salary_rule_id')
                if not advance or advance == '0':
                    raise ValidationError(_("Please configure a Salary Rule for Leave Salary in the settings."))
                leave_sal_refund_rule = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.leave_sal_rule_refund_id')
                if not leave_sal_refund_rule or leave_sal_refund_rule == '0':
                    raise ValidationError(_("Please configure a Rule for Leave Salary Refund in the settings."))

            # vals = {
            #     'employee_id': rec.employee_id.id,
            #     'salary_rule_id': int(advance),
            #     'amount': rec.adv_amount,
            #     'date': date.today(),
            #     'effective_date': rec.effective_date,
            #     'notes': rec.remarks,
            #     # 'contract_id': rec.contract_id.id,
            #     'state': 'approve',
            #     'salary_advance_id': rec.id,
            #     'ref': rec.name
            # }
            # payroll_transaction = self.env['payroll.transaction'].create(vals)
            # rec.payroll_transaction_id = payroll_transaction.id

            # creating payroll transaction for refund
            if rec.type == 'advance':
                vals = {
                    'employee_id': rec.employee_id.id,
                    'salary_rule_id': int(sal_advance_ret),
                    'amount': rec.adv_amount,
                    'date': date.today(),
                    'effective_date': rec.recovery_date,
                    'notes': rec.remarks,
                    # 'contract_id': rec.contract_id.id,
                    'state': 'approve',
                    'salary_advance_id': rec.id,
                    'ref': "Refund : " + rec.name
                }
                r_payroll_transaction = self.env['payroll.transaction'].create(vals)
                rec.refund_payroll_transaction_id = r_payroll_transaction.id
            else:
                for i in rec.leave_salary_month_ids:
                    vals = {
                        'employee_id': rec.employee_id.id,
                        'salary_rule_id': int(leave_sal_refund_rule),
                        'amount': i.amount,
                        'date': date.today(),
                        'effective_date': i.date,
                        'notes': rec.remarks,
                        # 'contract_id': rec.contract_id.id,
                        'state': 'approve',
                        'salary_advance_id': rec.id,
                        'ref': 'Refund : ' + rec.name
                    }
                    payroll_transaction = self.env['payroll.transaction'].create(vals)
                    i.r_payroll_transaction_id = payroll_transaction.id

        return True

    def reject_account_manager(self):
        """ Action for rejecting expense"""
        for rec in self:
            rec.state = 'reject'

    def reject_adv(self):
        """ Action for rejecting Advance """
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.is_user_approved = False

    @api.onchange('employee_id', 'type', 'no_of_months')
    def onchange_emp_type(self):
        for rec in self:
            if rec.employee_id and rec.type == 'leave_salary':
                rec.adv_amount = 0
                if rec.company_id.allow_probation_benefits:
                    states = ['open','probation']
                else:
                    states = ['open']
                contract_obj = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)[:1]
                rec.adv_amount = sum(contract_obj.salary_rule_ids.filtered(
                    lambda x: x.rule_type_id.category_id.code in ['BASIC', 'ALW']).mapped('amount')) * rec.no_of_months

    def request(self):
        res = super(SalaryAdvance, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.request_adv()
        return res

    def reject(self):
        res = super(SalaryAdvance, self).reject()
        for rec in self:
            rec.reject_adv()
        return res

    def approve(self):
        res = super(SalaryAdvance, self).approve()
        if not self.is_user_approved:
            self.approve_adv()
            self.is_user_approved = True
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.approve_account_manager()
        return res

    def cancel_sa(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            rec.payroll_transaction_id.state = 'cancel'
            if rec.refund_payroll_transaction_id:
                rec.refund_payroll_transaction_id.state = 'cancel'
            if rec.leave_salary_month_ids:
                for p in rec.leave_salary_month_ids:
                    p.r_payroll_transaction_id.state = 'cancel'


class SalaryStructure(models.Model):
    _inherit = 'hr.payroll.structure'

    max_percent = fields.Integer(string='Max.Salary Advance Percentage', help="Maximum salary advance percentage")
    advance_date = fields.Integer(string='Salary Advance-After days', help="Salary advance after days")
    company_id = fields.Many2one('res.company', string='Company', required=True, help="Company",
                                 default=lambda self: self.env.user.company_id)


# class SalaryStructureType(models.Model):
#     _inherit = 'hr.payroll.structure.type'
#
#     def write(self, vals):
#         """ Ensure contracts are updated when default_resource_calendar_id is changed in backend """
#         for rec in self:
#             if 'default_resource_calendar_id' in vals:
#                 contracts = self.env['hr.contract'].sudo().search([
#                     ('state', '=', 'open'),
#                     ('structure_type_id', '=', rec.id)
#                 ])
#                 for cont in contracts:
#                     cont.resource_calendar_id = vals['default_resource_calendar_id']
#         return super(SalaryStructureType, self).write(vals)



class LeaveSalaryMonths(models.Model):
    _name = 'leave.salary.months'

    advance_id = fields.Many2one('hr.salary.advance')
    date = fields.Date('Date')
    amount = fields.Float('Amount')
    r_payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction Refund', ondelete='cascade')
