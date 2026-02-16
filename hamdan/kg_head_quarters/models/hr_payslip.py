import logging
import math
import calendar
from odoo.osv import expression
from collections import defaultdict
from datetime import datetime, timedelta, time

from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, tools, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError, ValidationError
from odoo.tools import format_date

from odoo.tools import parse_date

_logger = logging.getLogger(__name__)

try:
    from num2words import num2words
except ImportError:
    _logger.warning("The num2words python library is not installed, amount-to-text features won't be fully available.")
    num2words = None


class HrPayslipInput(models.Model):
    _inherit = 'hr.payslip.input'

    loan_line_id = fields.Many2one('hr.loan.line', string="Loan Installment", help="Loan installment")
    loan_val = fields.Boolean('Loan Val')

    insurance_line_id = fields.Many2one('hr.loan.line', string="Insurance")


class HrPayslip(models.Model):
    _name = 'hr.payslip'
    _inherit = ['hr.payslip', 'approval.mixin']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    overtime_hours = fields.Float('Overtime Hrs', compute='compute_overtime_unpaid')
    unpaid_leaves = fields.Float('Unpaid Leaves', compute='compute_overtime_unpaid')
    duration = fields.Float()
    employee_type = fields.Selection(related='employee_id.employee_type')
    current_month_days = fields.Float(compute='compute_current_dates')

    sick_leave_days = fields.Float(string="Current Sick Leave Days", compute="_compute_sick_leave_days", store=True)
    sick_leave_before = fields.Float(string="Sick Leave Days before", compute="_compute_sick_leave_days", store=True)
    # public_holidays = fields.One2many(
    #     'resource.calendar.leaves', string='Public Holidays')

    # @api.depends('date_from', 'date_to', 'contract_id')
    # def _compute_public_holidays(self):
    #     for payslip in self:
    #         payslip.public_holidays = False
    #         if payslip.date_from and payslip.date_to and payslip.contract_id:
    #             calendar = payslip.contract_id.resource_calendar_id
    #             if calendar:
    #                 payslip.public_holidays = self.env['resource.calendar.leaves'].search([
    #                     ('calendar_id', '=', calendar.id),
    #                     ('date_from', '<=', payslip.date_to),
    #                     ('date_to', '>=', payslip.date_from),
    #                     ('company_id', '>=', payslip.company_id.id),
    #                 ])


    @api.depends('employee_id', 'date_from', 'date_to')
    def _compute_sick_leave_days(self):
        sick_leave_id = [self.env.ref('hr_holidays.holiday_status_sl').id]
        sick_leaves = self.env['hr.leave.type'].sudo().search([('work_entry_type_id.code', 'ilike', 'SICK')])
        if sick_leaves:
            sick_leave_id.extend(sick_leaves.ids)
        for payslip in self:
            if payslip.date_from and payslip.date_to:
                year_start = payslip.date_from.replace(month=1, day=1)
                sick_leaves_before = self.env['hr.leave'].search([
                    ('employee_id', '=', payslip.employee_id.id),
                    ('state', '=', 'validate'),
                    ('request_date_from', '>=', year_start),
                    ('request_date_to', '<', payslip.date_from),
                    ('holiday_status_id', 'in', sick_leave_id)
                ])

                # sick_leaves_before = self.env['hr.leave'].search([
                #     ('employee_id', '=', payslip.employee_id.id),
                #     ('state', '=', 'validate'),
                #     ('holiday_status_id', 'in', sick_leave_id),
                #     '|',  # OR condition to capture leaves that overlap the range
                #     '&',
                #     ('request_date_from', '<', payslip.date_from),
                #     ('request_date_to', '>=', year_start),
                #     '&',
                #     ('request_date_from', '>=', year_start),
                #     ('request_date_from', '<', payslip.date_from)
                # ])
                payslip.sick_leave_before = sum(
                    sick_leaves_before.mapped('number_of_days')) if sick_leaves_before else 0
                sick_leaves = self.env['hr.leave'].search([
                    ('employee_id', '=', payslip.employee_id.id),
                    ('state', '=', 'validate'),
                    ('request_date_from', '>=', payslip.date_from),
                    ('request_date_to', '<=', payslip.date_to),
                    ('holiday_status_id', 'in', sick_leave_id)
                ])

                # sick_leaves = self.env['hr.leave'].search([
                #     ('employee_id', '=', payslip.employee_id.id),
                #     ('state', '=', 'validate'),
                #     ('holiday_status_id', 'in', sick_leave_id),
                #     '|',
                #     '&',
                #     ('request_date_from', '<=', payslip.date_to),
                #     ('request_date_to', '>=', payslip.date_from),
                #     '&',
                #     ('request_date_from', '>=', payslip.date_from),
                #     ('request_date_from', '<=', payslip.date_to)
                # ])
                payslip.sick_leave_days = sum(sick_leaves.mapped('number_of_days')) if sick_leaves else 0

            else:
                payslip.sick_leave_days = 0
                payslip.sick_leave_before = 0

    def compute_current_dates(self):
        for rec in self:
            current_date = rec.date_to
            rec.current_month_days = calendar.monthrange(current_date.year, current_date.month)[1]

    # def calc_rule_amount(self, contract_id, payslip, emp_id, date_from, date_to, code):
    #     fixed_amount = variable_amount = amount = 0
    #     payslip = payslip.dict
    #     current_month_days = payslip.current_month_days
    #     delta = (date_to - date_from)
    #     duration = delta.days + 1
    #     salary_structure = payslip.struct_id
    #     rule_id = salary_structure.rule_ids.filtered(lambda l: l.code == code)
    #     salary_rule_ids = contract_id.salary_rule_ids
    #     for salary_rule in salary_rule_ids:
    #         if salary_rule.rule_type_id.code == code:
    #             amount = salary_rule.amount
    #     payroll_transactions = self.env['payroll.transaction'].search(
    #         [('employee_id', '=', emp_id.id), ('effective_date', '>=', date_from),
    #          ('effective_date', '<=', date_to), ('state', '=', 'approve'),
    #          ('salary_rule_id', '=', rule_id.id)])
    #     fixed_amount = (amount / current_month_days) * duration if amount else 0
    #     variable_amount = sum(payroll_transactions.mapped('amount')) if payroll_transactions else 0
    #     result = fixed_amount + variable_amount
    #     return result

    def calc_rule_amount(self, contract_id, payslip, emp_id, date_from, date_to, code):
        fixed_amount = variable_amount = amount = 0
        payslip = payslip.dict
        current_month_days = payslip.current_month_days
        contract_start_date = contract_id.date_start
        contract_end_date = contract_id.date_end
        if contract_start_date > date_from:
            date_from = contract_start_date
        if contract_end_date and contract_end_date < date_to:
            date_to = contract_end_date
        delta = (date_to - date_from)
        duration = delta.days + 1
        salary_structure = payslip.struct_id
        rule_id = salary_structure.rule_ids.filtered(lambda l: l.code == code)
        salary_rule_ids = contract_id.salary_rule_ids
        for salary_rule in salary_rule_ids:
            if salary_rule.rule_type_id.code == code:
                amount = salary_rule.amount
        payroll_transactions = self.env['payroll.transaction'].search(
            [('employee_id', '=', emp_id.id), ('effective_date', '>=', date_from), ('effective_date', '<=', date_to),
             ('state', '=', 'approve'), ('salary_rule_id', '=', rule_id.id)])
        fixed_amount = (amount / current_month_days) * duration if amount else 0
        variable_amount = sum(payroll_transactions.mapped('amount')) if payroll_transactions else 0
        result = fixed_amount + variable_amount

        return result

    @api.onchange('employee_id', 'date_from', 'date_to')
    def onchange_payslip(self):
        for rec in self:
            if rec.employee_id:
                payslip_id = self.search([('employee_id', '=', rec.employee_id.id), ('date_from', '=', rec.date_from),
                                          ('date_to', '=', rec.date_to), ('state', '!=', 'draft')])
                if payslip_id:
                    raise ValidationError(_('Payslip is already create for this date range'))

    @api.depends('employee_id', 'date_from', 'date_to', 'contract_id')
    def compute_overtime_unpaid(self):
        for rec in self:
            rec.overtime_hours = False
            rec.unpaid_leaves = False
            rec.duration = False
            # rec.current_month_days = False
            if rec.employee_id and rec.contract_id:
                leave_type = self.env['hr.leave.type'].search([('unpaid', '=', True)])
                leave_id = self.env['hr.leave'].search(
                    [('all_employee_ids', '=', rec.employee_id.id), ('date_from', '>=', rec.date_from),
                     ('date_to', '<=', rec.date_to), ('holiday_status_id', 'in', leave_type.ids),
                     ('state', '=', 'validate')])
                if (rec.date_from and rec.date_to) and (rec.date_from < rec.date_to):
                    contract_start_date = rec.contract_id.date_start
                    contract_end_date = rec.contract_id.date_end
                    if contract_start_date > rec.date_from:
                        date_from = contract_start_date
                    else:
                        date_from = rec.date_from
                    if contract_end_date and contract_end_date < rec.date_to:
                        date_to = contract_end_date
                    else:
                        date_to = rec.date_to
                    delta = (date_to - date_from)
                    rec.duration = delta.days + 1

                extra_hours_objs = self.env['overtime.request'].sudo().search(
                    [('employee_id', '=', self.employee_id.id), ('state', '=', 'approve'),
                     ('ot_batch_id.company_id', '=', self.company_id.id)])
                current_period_ot = extra_hours_objs.filtered(
                    lambda x: x.effective_date.month == int(self.date_to.month) and x.effective_date.year == int(
                        self.date_to.year))
                rec.overtime_hours = sum(current_period_ot.mapped('hours_worked')) if extra_hours_objs else 0

                # if attendance_id:
                #     rec.overtime_hours = round(sum(attendance_id.mapped('ot_hrs')), 2)
                if rec.employee_id.employee_type != 'omani':
                    if leave_id:
                        rec.unpaid_leaves = sum(leave_id.mapped('number_of_days_display'))

    # @api.model
    # def compute_sheet(self):
    #     res = super(HrPayslip, self).compute_sheet()
    #     # for rec in self:
    #     #     if rec.is_done == False:
    #     #         raise UserError(_("You cannot Confirm the Pay Slip without Approval"))
    #     return res

    def input_data_line(self, name, amount, loan):
        """ This function helps add loan line """
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'LO')])
            check_lines = []
            line = (0, 0, {
                'input_type_id': new_name,
                'amount': amount,
                'name': 'LOAN',
                'loan_line_id': loan
            })
            check_lines.append(line)
            data.input_line_ids = check_lines

    def input_advance_data_line(self, name, amount, ):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'SAR')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    def input_acc_data_line(self, amount):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'ACCOMM')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    def input_ticket_data_line(self, amount, ):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'AIR')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    def input_bonus_data_line(self, name, amount, ):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'BONUS')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    def input_insurance_data_line(self, name, amount, ):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'INSURANCE')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    def input_grat_data_line(self, name, amount, ):
        for data in self:
            new_name = self.env['hr.payslip.input.type'].search([
                ('code', '=', 'GRAT')])
            data.write({
                'input_line_ids': [(0, 0, {
                    'input_type_id': new_name,
                    'amount': amount
                })],
            })

    # @api.onchange('struct_id', 'date_from', 'date_to', 'employee_id')
    # def onchange_employee_rule(self):
    #     for data in self:
    #         if (not data.employee_id) or (not data.date_from) or (not data.date_to):
    #             return
    #         if data.input_line_ids.input_type_id:
    #             data.input_line_ids = [(5, 0, 0)]
    #         loan_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'LO')
    #         adv_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'SAR')
    #         bonus_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'BONUS')
    #         insurance_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'INSURANCE')
    #         grat_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'GRAT')
    #         acc_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'ACCOMM')
    #         airticket_line = data.struct_id.rule_ids.filtered(
    #             lambda x: x.code == 'AIR')
    #         if loan_line:
    #             get_amount = self.env['hr.loan'].search([
    #                 ('employee_id', '=', data.employee_id.id),
    #                 ('state', '=', 'approve')
    #             ], limit=1)
    #             if get_amount:
    #                 for lines in get_amount:
    #                     for line in lines.loan_lines:
    #                         if data.date_from <= line.date <= data.date_to:
    #                             if not line.paid:
    #                                 amount = line.amount
    #                                 name = loan_line.id
    #                                 loan = line
    #                                 self.input_data_line(name, amount, loan)
    #         if adv_line:
    #             get_employee_amount = self.env['hr.salary.advance'].search([
    #                 ('employee_id', '=', data.employee_id.id),
    #                 ('state', '=', 'approve')
    #             ], )
    #             if get_employee_amount:
    #                 for advance in get_employee_amount:
    #                     if data.date_from <= advance.request_date <= data.date_to:
    #                         amount = advance.adv_amount
    #                         name = advance.name
    #                         self.input_advance_data_line(name, amount)
    #         if bonus_line:
    #             get_employee_bonus_amount = self.env['hr.bonus'].search([
    #                 ('employee_ids', 'in', data.employee_id.id),
    #                 ('state', '=', 'confirm')
    #             ], )
    #             if get_employee_bonus_amount:
    #                 for bonus in get_employee_bonus_amount:
    #                     if data.date_from <= bonus.date <= data.date_to:
    #                         amount = bonus.bonus_amount
    #                         name = bonus.name
    #                         self.input_bonus_data_line(name, amount)
    #         if insurance_line:
    #             get_employee_insurance_amount = self.env['hr.insurance'].search([
    #                 ('employee_id', '=', data.employee_id.id),
    #                 ('state', '=', 'submit')
    #             ], )
    #             if get_employee_insurance_amount:
    #                 for insurance in get_employee_insurance_amount:
    #                     for line in insurance.insurance_lines_ids:
    #                         if data.date_from <= line.date <= data.date_to:
    #                             amount = line.amount
    #                             name = insurance.name
    #                             self.input_insurance_data_line(name, amount)
    #         if grat_line:
    #             get_employee_grat_amount = self.env['hr.gratuity'].search([
    #                 ('employee_id', '=', data.employee_id.id), ('state', '=', 'approve')])
    #             if get_employee_grat_amount:
    #                 for grat in get_employee_grat_amount:
    #                     # if grat.grat_eligible:
    #                     if data.date_from <= grat.grat_date <= data.date_to:
    #                         amount = grat.employee_gratuity_amount
    #                         name = grat.name
    #                         self.input_grat_data_line(name, amount)
    #         if acc_line:
    #             acc_employee = self.env['hr.accommodation'].search([
    #                 ('employee_id', '=', data.employee_id.id), ('state', '=', 'approve')])
    #             if acc_employee:
    #                 for acc in acc_employee:
    #                     if data.date_from <= acc.acc_date <= data.date_to:
    #                         amount = acc.rent
    #                         self.input_acc_data_line(amount)
    #         if airticket_line:
    #             ticket_employee = self.env['hr.accommodation'].search([
    #                 ('employee_id', '=', data.employee_id.id),
    #                 ('state', '=', 'approve')
    #             ], )
    #             if ticket_employee:
    #                 for ticket in ticket_employee:
    #                     if data.date_from <= ticket.air_ticket_date <= data.date_to:
    #                         amount = ticket.total_air_fare
    #                         self.input_ticket_data_line(amount)

    def amount_to_text_no_label(self, amount):
        self.ensure_one()

        def _num2words(number, lang):
            try:
                return num2words(number, lang=lang).title()
            except NotImplementedError:
                return num2words(number, lang='en').title()

        if num2words is None:
            logging.getLogger(__name__).warning("The library 'num2words' is missing, cannot render textual amounts.")
            return ""

        formatted = "%.{0}f".format(self.currency_id.decimal_places) % amount
        parts = formatted.partition('.')
        integer_value = int(parts[0])
        fractional_value = int(parts[2] or 0)

        lang = tools.get_lang(self.env)
        amount_words = tools.ustr('{amt_value}').format(
            amt_value=_num2words(integer_value, lang=lang.iso_code),

        )
        if not self.currency_id.is_zero(amount - integer_value):
            amount_words += ' ' + _('and') + tools.ustr(' {amt_value}').format(
                amt_value=_num2words(fractional_value, lang=lang.iso_code), )

        return amount_words

    def get_ot_ids(self):
        """Returns the overtime rule IDs required for the payslip report to display hours
        for salary rules related to overtime."""
        return [
            self.env.ref('kg_head_quarters.hr_payslip_rule_ot_leave'),
            self.env.ref('kg_head_quarters.hr_payslip_rule_ot_week'),
            self.env.ref('kg_head_quarters.hr_rule_ot')
        ]

    def get_ot_hrs(self, rule, emp, date_from, date_to, company):
        ot_type = 'week_days' if rule == self.env.ref('kg_head_quarters.hr_payslip_rule_ot_week') else 'leave_days'
        extra_hours_objs = self.env['overtime.request'].sudo().search(
            [('employee_id', '=', emp.id), ('state', '=', 'approve'), ('type', '=', ot_type),
             ('ot_batch_id.company_id', '=', company.id)])
        current_period_ot = extra_hours_objs.filtered(
            lambda x: x.effective_date.month == int(date_to.month) and x.effective_date.year == int(
                date_to.year))
        overtime_hours = sum(current_period_ot.mapped('hours_worked')) if extra_hours_objs else 0
        return overtime_hours

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            if vals.get('employee_id'):
                emp_id = vals.get('employee_id')
                date_from = vals.get('date_from')
                date_to = vals.get('date_to')
                company = vals.get('company_id')
                payslip_id = self.search(
                    [('employee_id', '=', emp_id), ('date_from', '>=', date_from), ('company_id', '=', company),
                     ('date_to', '<=', date_to), ('state', 'not in', ['cancel'])])
                if payslip_id:
                    emp_obj = self.env['hr.employee'].browse(emp_id)
                    raise ValidationError(
                        _("A payslip has already been created for '%s' within the date range '%s - %s'" % (
                            emp_obj.display_name, str(date_from), str(date_to))))

        return super(HrPayslip, self).create(vals_list)


class HrPayslipInputType(models.Model):
    _inherit = 'hr.payslip.input.type'

    input_id = fields.Many2one('hr.salary.rule')


class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    company_id = fields.Many2one('res.company', 'Company', copy=False, readonly=True, help="Comapny",
                                 default=lambda self: self.env.user.company_id)


class HrPayrollStructure(models.Model):
    _inherit = 'hr.payroll.structure'

    company_id = fields.Many2one('res.company', 'Company', copy=False, readonly=True, help="Comapny",
                                 default=lambda self: self.env.user.company_id)


class HrPayslipEmployees(models.TransientModel):
    _inherit = 'hr.payslip.employees'

    is_junior_staff = fields.Boolean(default=False, string="Junior Staff")

    def _get_available_contracts_domain(self):
        """Overrides the _get_available_contracts_domain method to include employees with a probation contract state in the batch payslip."""
        return [('contract_ids.state', 'in', ('open', 'close', 'probation')), ('company_id', '=', self.env.company.id)]

    @api.depends('department_id', 'is_junior_staff')
    def _compute_employee_ids(self):
        """Overrides the `_compute_employee_ids` method to include a filter for junior staff employees."""
        for wizard in self:
            domain = wizard._get_available_contracts_domain()
            if wizard.department_id:
                domain = expression.AND([
                    domain,
                    [('department_id', 'child_of', self.department_id.id)]
                ])
            if wizard.is_junior_staff:
                domain = expression.AND([
                    domain,
                    [('is_junior_staff', '=', True)]
                ])
            wizard.employee_ids = self.env['hr.employee'].search(domain)
#
#     def compute_sheet(self):
#         for rec in self:
#             rec.ensure_one()
#             if not rec.env.context.get('active_id'):
#                 from_date = fields.Date.to_date(self.env.context.get('default_date_start'))
#                 end_date = fields.Date.to_date(self.env.context.get('default_date_end'))
#                 today = fields.date.today()
#                 first_day = today + relativedelta(day=1)
#                 last_day = today + relativedelta(day=31)
#                 if from_date == first_day and end_date == last_day:
#                     batch_name = from_date.strftime('%B %Y')
#                 else:
#                     batch_name = _('From %s to %s', format_date(self.env, from_date), format_date(self.env, end_date))
#                 payslip_run = self.env['hr.payslip.run'].create({
#                     'name': batch_name,
#                     'date_start': from_date,
#                     'date_end': end_date,
#                 })
#             else:
#                 payslip_run = self.env['hr.payslip.run'].browse(self.env.context.get('active_id'))
#
#             employees = self.with_context(active_test=False).employee_ids
#
#             if not employees:
#                 raise UserError(_("You must select employee(s) to generate payslip(s)."))
#
#             # else:
#
#             # Prevent a payslip_run from having multiple payslips for the same employee
#             employees -= payslip_run.slip_ids.employee_id
#             payslips = self.env['hr.payslip']
#             Payslip = self.env['hr.payslip']
#             for emp in employees:
#                 payslip_id = Payslip.search([('employee_id', '=', emp.id), ('date_from', '=', payslip_run.date_start),
#                                              ('date_to', '=', payslip_run.date_end), ('state', '!=', 'draft')])
#                 if payslip_id:
#                     raise ValidationError(
#                         _("Payslip for '%s' is already created for this date range" % emp.name))
#
#             success_result = {
#                 'type': 'ir.actions.act_window',
#                 'res_model': 'hr.payslip.run',
#                 'views': [[False, 'form']],
#                 'res_id': payslip_run.id,
#             }
#             if not employees:
#                 return success_result
#
#             contracts = employees._get_contracts(
#                 payslip_run.date_start, payslip_run.date_end, states=['open', 'close']
#             ).filtered(lambda c: c.active)
#             contracts.generate_work_entries(payslip_run.date_start, payslip_run.date_end)
#             # work_entries = self.env['hr.work.entry'].search([
#             #     ('date_start', '<=', payslip_run.date_end),
#             #     ('date_stop', '>=', payslip_run.date_start),
#             #     ('employee_id', 'in', employees.ids),
#             # ])
#             # self._check_undefined_slots(work_entries, payslip_run)
#             #
#             # if (self.structure_id.type_id.default_struct_id == self.structure_id):
#             #     work_entries = work_entries.filtered(lambda work_entry: work_entry.state != 'validated')
#             #     if work_entries._check_if_error():
#             #         work_entries_by_contract = defaultdict(lambda: self.env['hr.work.entry'])
#             #
#             #         for work_entry in work_entries.filtered(lambda w: w.state == 'conflict'):
#             #             work_entries_by_contract[work_entry.contract_id] |= work_entry
#             #
#             #         for contract, work_entries in work_entries_by_contract.items():
#             #             conflicts = work_entries._to_intervals()
#             #             time_intervals_str = "\n - ".join(['', *["%s -> %s" % (s[0], s[1]) for s in conflicts._items]])
#             #         return {
#             #             'type': 'ir.actions.client',
#             #             'tag': 'display_notification',
#             #             'params': {
#             #                 'title': _('Some work entries could not be validated.'),
#             #                 'message': _('Time intervals to look for:%s', time_intervals_str),
#             #                 'sticky': False,
#             #             }
#             #         }
#
#             default_values = Payslip.default_get(Payslip.fields_get())
#             payslips_vals = []
#             for contract in rec._filter_contracts(contracts):
#                 values = dict(default_values, **{
#                     'name': _('New Payslip'),
#                     'employee_id': contract.employee_id.id,
#                     'payslip_run_id': payslip_run.id,
#                     'date_from': payslip_run.date_start,
#                     'date_to': payslip_run.date_end,
#                     'contract_id': contract.id,
#                     'struct_id': self.structure_id.id or contract.structure_type_id.default_struct_id.id,
#                 })
#                 payslips_vals.append(values)
#             payslips = Payslip.with_context(tracking_disable=True).create(payslips_vals)
#             payslips._compute_name()
#             payslips.compute_sheet()
#             payslip_run.state = 'verify'
#
#             return success_result
