from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
# import datetime
from datetime import datetime
import calendar

from odoo.tools.populate import compute


# from datetime import date, datetime, time


class HRGratuity(models.Model):
    _name = 'hr.gratuity'
    _description = 'HR Gratuity'
    # _rec_name = 'employee_id'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True,
                       default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Employee')
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    contract_id = fields.Many2one('hr.contract', string="Contract", compute="_compute_contract")
    notes = fields.Html(string="Description")
    grat_date = fields.Date(string="End of Service", required=True)
    wage_type = fields.Selection(
        [('monthly', 'Monthly Fixed Wage'), ('hourly', 'Hourly Wage')],
        help="Select the wage type monthly or hourly")
    employee_gratuity_years = fields.Float(string='Years of Service',
                                           readonly=True, store=True,
                                           help="Employee gratuity years", digits=(16, 1))
    employee_gratuity_days = fields.Float(string='Total Days',
                                          store=True,
                                          help="Employee Total days", digits=(16, 1))
    employee_basic_salary = fields.Float(string='Basic Salary',
                                         readonly=True,
                                         help="Employee's basic salary.", )
    employee_gross_salary = fields.Float(string='Gross Salary',
                                         readonly=True,
                                         help="Employee's Gross salary.")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
    employee_gratuity_amount = fields.Float(string='Gratuity',
                                            readonly=True, store=True, compute='_compute_employee_gratuity',
                                            help="Gratuity amount for the employee. \it is calculated If the wage type is hourly then gratuity payment is calculated as employee basic salary * Employee Daily Wage Days * gratuity configration rule percentage * gratuity calculation years.orIf the wage type is monthly then gratuity payment is calculated as employee basic salary * (Working Days/Employee Daily Wage Days) * gratuity configration rule percentage * gratuity calculation years.")

    gratiuity_configuration_id = fields.Many2one('gratuity.config', string="Gratuity Configuration")
    # grat_eligible = fields.Boolean('Gratuity Pay', default=False, compute="_compute_gratuity")
    gratuity_journal = fields.Many2one('account.journal', help="Journal for the gratuity")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submit', 'Waiting For Approval'),
        ('approve', 'Approved'), ('reject', 'Rejected'),
        ('cancel', 'Cancelled')],
        default='draft', tracking=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    grat_approved_date = fields.Date("Gratuity Approved Date")
    # salary_rule_id = fields.Many2one('hr.salary.rule', string="Salary Rule", required=True)
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date")
    remarks = fields.Char(string="Remarks", required=True)
    # payroll_transaction_id = fields.Many2one('payroll.transaction', "payroll Transaction", ondelete='cascade')
    gratuity_line_ids = fields.One2many('hr.gratuity.line', 'gratuity_id', store=True,
                                        compute='_compute_gratuity_line_ids',
                                        readonly=False)
    employee_account_id = fields.Many2one('account.account', string="Credit Account")
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    journal_id = fields.Many2one('account.journal', string="Journal")
    move_id = fields.Many2one('account.move', 'Entry', copy=False, Tracking=True)
    annual_settlement = fields.Float('Annual Leave Settlement', compute='_compute_employee_gratuity')
    total_amt = fields.Float('Total', compute='_compute_employee_gratuity')
    calculate_grat = fields.Boolean(default=True, string="Calculate Gratuity")
    based_on = fields.Selection([
        ('basic', 'Basic'),
        ('gross', 'Gross')], string="Based on",
        default='basic', required=True)
    settlement_type = fields.Selection([
        ('annual', 'Annual Leave'),
        ('final', 'Final Settlement')], string="Type",
        default='annual', required=True)
    allowance_line_ids = fields.One2many('hr.gratuity.alw.line', 'gratuity_id', store=True,
                                         compute='_compute_gratuity_line_ids',
                                         readonly=False)
    ticket_type = fields.Selection([('air', 'Air'),
                                    ('air_bus', 'Air and Bus'),
                                    ('air_taxi', 'Air and Taxi'),
                                    ('bus', 'Bus'),
                                    ('company_car', 'Company Car'),
                                    ('rental_car', 'Rental Car')], readonly=False,
                                   store=True)
    bus_ticket_eligibility = fields.Float('Bus Ticket Eligibility', readonly=False)
    air_ticket_eligibility = fields.Float('Air Ticket Eligibility', readonly=False)
    emp_clearance_id = fields.Many2one('employee.clearance', string="Employee Clearance")
    emp_clearance_id_readonly = fields.Boolean(default=False)
    unallowed_employee_ids = fields.Many2many('hr.employee', 'unallowed_employee_ids_rel',
                                              compute='_compute_unallowed_employee_ids')

    @api.depends('settlement_type', 'employee_id', 'emp_clearance_id')
    def _compute_unallowed_employee_ids(self):
        for rec in self:
            if rec.settlement_type == 'annual' and rec.emp_clearance_id.id == False:
                rec.unallowed_employee_ids = self.env['employee.clearance'].sudo().search(
                    [('state', '=', 'approve')]).mapped('employee_id').ids
            else:
                rec.unallowed_employee_ids = False

    @api.onchange('emp_clearance_id')
    def onchange_emp_clearance_id(self):
        for rec in self:
            if rec.emp_clearance_id:
                rec.employee_id = rec.emp_clearance_id.employee_id.id

    @api.depends('employee_id')
    def _compute_accounts(self):
        for rec in self:
            grt_cred_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.settlement_cr_account_id')
            rec.employee_account_id = int(grt_cred_acc_id) if grt_cred_acc_id else False

            grt_deb_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.settlement_deb_account_id')
            rec.debit_account_id = int(grt_deb_acc_id) if grt_deb_acc_id else False

            grt_journal_acc_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.settlement_journal_id')
            rec.journal_id = int(grt_journal_acc_id) if grt_journal_acc_id else False

    @api.depends('grat_date', 'employee_id', 'gratuity_line_ids', 'allowance_line_ids', 'calculate_grat',
                 'settlement_type', 'based_on')
    def _compute_employee_gratuity(self):
        if self.contract_id and self.grat_date:
            self.employee_basic_salary = sum(
                self.contract_id.salary_rule_ids.filtered(lambda b: b.rule_type_id.category_id.code == 'BASIC').mapped(
                    'amount'))
            self.employee_gross_salary = sum(self.contract_id.salary_rule_ids.filtered(
                lambda b: b.rule_type_id.category_id.code in ['BASIC', 'ALW']).mapped(
                'amount'))
            # last_wrking_day = datetime.datetime.strptime(str(self.grat_date), "%Y-%m-%d")
            last_wrking_day = datetime.strptime(str(self.grat_date), "%Y-%m-%d")
            absence_records = self.env['hr.leave'].sudo().search(
                [('employee_id', '=', self.employee_id.id), ('state', '=', 'validate'),
                 ('holiday_status_id.absence', '=', True)])
            absence = sum(absence_records.mapped('number_of_days_display'))
            self.annual_settlement = absence
            join_date = datetime.strptime(str(self.joining_date), "%Y-%m-%d")
            self.employee_gratuity_years = (((last_wrking_day - join_date).days) - absence) / 365
            self.employee_gratuity_days = ((last_wrking_day - join_date).days) - absence
            # if self.employee_gratuity_years >= 1:
            if self.based_on == 'basic':
                one_day_basic_salary = self.employee_basic_salary / 30
            else:
                one_day_basic_salary = self.employee_gross_salary / 30

            total_days_in_service = self.employee_gratuity_years * 365

            if self.calculate_grat and self.settlement_type == 'final':
                # Check if the employee joined before August 1st, 2023
                august_1st_2023 = datetime.strptime("2023-08-01", "%Y-%m-%d")
                if join_date < august_1st_2023:
                    first_three_years = min(self.employee_gratuity_years, 3)
                    remaining_years = max(self.employee_gratuity_years - 3, 0)
                    gratuity_days_15 = (15 / 365) * (first_three_years * 365)
                    gratuity_days_30 = (30 / 365) * (remaining_years * 365)

                    gratuity_payable_days = gratuity_days_15 + gratuity_days_30
                else:
                    gratuity_payable_days = (30 / 365) * total_days_in_service

                # gratuity_payable_days = (30 / 365) * total_days_in_service
                employee_gratuity_amount = gratuity_payable_days * one_day_basic_salary

                self.employee_gratuity_amount = round(employee_gratuity_amount, 2)
                self.total_amt = round(employee_gratuity_amount, 2) + sum(
                    self.gratuity_line_ids.mapped('amount'))
            else:
                self.employee_gratuity_amount = 0
                self.total_amt = sum(self.gratuity_line_ids.mapped('amount')) + sum(
                    self.allowance_line_ids.mapped('amount'))

        else:
            self.employee_basic_salary = 0
            self.employee_gross_salary = 0
            self.employee_gratuity_years = 0
            self.employee_gratuity_amount = 0
            self.annual_settlement = 0
            self.total_amt = 0

    @api.depends('employee_id')
    def _compute_gratuity_line_ids(self):
        for rec in self:
            rec.gratuity_line_ids, rec.allowance_line_ids = [(5, 0, 0)], [(5, 0, 0)]
            gratuity = []
            alw_lst = []
            leaves = self.env['leave.encashment'].search(
                [('employee_id', '=', rec.employee_id.id), ('state', '=', 'approve')])
            for leave in leaves:
                gratuity.append((0, 0, {
                    'name': leave.name,
                    'amount': leave.amount
                }))

            rec.gratuity_line_ids = gratuity
            if rec.settlement_type == 'annual':
                allownaces = rec.contract_id.salary_rule_ids.filtered(
                    lambda x: x.rule_type_id.category_id.code in ['ALW'])
                for alw in allownaces:
                    alw_lst.append((0, 0, {
                        'name': alw.rule_type_id.name,
                        'amount': alw.amount,

                    }))
                rec.allowance_line_ids = alw_lst

    def approve(self):
        res = super(HRGratuity, self).approve()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if not approval_vals.get('next_approval'):
            self.employee_id.prev_gratuity_date = fields.Date.today()
            self.grat_approved_date = fields.Date.today()
            self.state = 'approve'
            partner = self.employee_id.address_home_id
            if not partner:
                raise ValidationError(_('The employee Doesnt Have correspondent partner'))
            timenow = fields.date.today()
            amount = self.total_amt
            name = self.employee_id.name + "Gratuity Settlement - " + self.name
            tax_ids = self.env['account.tax'].search(
                [('type_tax_use', '=', 'purchase'), ('amount', '=', 0), ('company_id', '=', self.company_id.id)],
                limit=1)
            line_ids = []
            line_vals = (0, 0, {
                'name': name,
                'tax_ids': [(6, 0, tax_ids.ids)],
                'quantity': 1,
                'price_unit': amount,
            })
            line_ids.append(line_vals)
            move = self.env['account.move'].create({
                'move_type': 'in_invoice',
                'invoice_date': timenow,
                'company_id': self.company_id.id,
                'partner_id': partner.id,
                'desc': self.name,
                'invoice_line_ids': line_ids

            })
            move.action_post()
            self.move_id = move.id

            # bill = self.env['account.move'].create({
            #     'move_type': 'in_invoice',
            #     'partner_id': partner.id,
            #     'invoice_date': timenow,
            #     'date': timenow,
            #     'invoice_line_ids': [(0, 0, {
            #         'name': name,
            #         'quantity': 1,
            #         'price_unit': amount,
            #         'account_id': debit_account_id,
            #     })],})
            # debit_vals = {
            #     'name': name,
            #     'account_id': debit_account_id,
            #     'journal_id': journal_id,
            #     'date': timenow,
            #     'debit': amount > 0.0 and amount or 0.0,
            #     'credit': amount < 0.0 and -amount or 0.0,
            # }
            # credit_vals = {
            #     'name': name,
            #     'account_id': credit_account_id,
            #     'journal_id': journal_id,
            #     'date': timenow,
            #     'debit': amount < 0.0 and -amount or 0.0,
            #     'credit': amount > 0.0 and amount or 0.0,
            #
            # }
            # vals = {
            #     'name': 'Settlement For' + ' ' + name,
            #     'narration': name,
            #     'ref': reference,
            #     'journal_id': journal_id,
            #     'date': timenow,
            #     'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            # }

            #
            # employee_grat_salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
            #     'kg_head_quarters.gratuity_salary_rule_id')
            # if not employee_grat_salary_rule_id:
            #     raise ValidationError(_("Please configure a Salary Rule for Employee Gratuity in the settings."))
            # # Creating record in payroll transaction for corresponding date
            # for gratuity in self:
            #     vals = {
            #         'employee_id': gratuity.employee_id.id,
            #         'salary_rule_id': int(employee_grat_salary_rule_id),
            #         'amount': gratuity.employee_gratuity_amount,
            #         'date': fields.Date.today(),
            #         'effective_date': gratuity.effective_date,
            #         'notes': gratuity.remarks,
            #         'state': 'approve',
            #         'employee_gratuity_id': gratuity.id,
            #         'employee_gratuity_id': self.id,
            #         'ref': gratuity.name
            #     }
            #     payroll_transaction = self.env['payroll.transaction'].create(vals)
            # gratuity.payroll_transaction_id = payroll_transaction.id

        return res

    @api.depends('employee_id')
    def _compute_contract(self):
        for rec in self:
            if rec.employee_id:
                if rec.company_id.allow_probation_benefits:
                    states = ['open', 'probation']
                else:
                    states = ['open']
                rec.contract_id = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)[:1].id
                rec.bus_ticket_eligibility = rec.contract_id.bus_ticket_eligibility
                rec.air_ticket_eligibility = rec.contract_id.air_ticket_eligibility
            else:
                rec.contract_id = False
                rec.bus_ticket_eligibility = 0
                rec.air_ticket_eligibility = 0

    # @api.depends('gratiuity_configuration_id', 'employee_id')
    # def _compute_gratuity(self):
    #     # self.grat_date = False
    #     self.grat_eligible = False
    #     for rec in self:
    #         if rec.gratiuity_configuration_id.type == 'blue_collar':
    #             res_obj = self.env['hr.resignation'].search(
    #                 [('employee_id', '=', rec.employee_id.id), ('state', 'in', ['confirm', 'approved'])])
    #             if res_obj:
    #                 rec.grat_eligible = True
    #                 # rec.grat_date = res_obj.approved_revealing_date
    #         elif rec.gratiuity_configuration_id.type == 'staff':
    #             if rec.employee_gratuity_years % 2 == 0:
    #                 rec.grat_eligible = True
    # rec.grat_date = fields.Date.today()

    @api.onchange('grat_date', 'employee_id')
    def onchange_grat_date(self):
        """Function triggers when employee change"""
        if not self.contract_id and not self.grat_date:
            self.employee_basic_salary = 0
            self.employee_gross_salary = 0
            self.employee_gratuity_years = 0

    @api.onchange('employee_id')
    def onchange_employee_id(self):
        for rec in self:
            if rec.employee_id:
                rec.ticket_type = rec.employee_id.ticket_type

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.gratuity')
        return super(HRGratuity, self).create(vals_list)

    def request_gratuity(self):
        """ Action for Requesting Gratuity"""
        for rec in self:
            # if rec.employee_gratuity_years >= 1:
            #     one_day_basic_salary = rec.employee_basic_salary / 30
            #     total_days_in_service = rec.employee_gratuity_years * 365
            #     gratuity_payable_days = (30 / 365) * total_days_in_service
            #     employee_gratuity_amount = gratuity_payable_days * one_day_basic_salary
            #     rec.employee_gratuity_amount = round(employee_gratuity_amount, 2)
            rec.state = 'submit'
            # rec.reset()

        # for rec in self:
        #     grat_value = 15
        #     if rec.employee_gratuity_years >= 3:
        #         grat_value = 30
        #         daily_wage = rec.employee_basic_salary / rec.gratiuity_configuration_id.employee_working_days
        #         gratuity_pay_per_year = daily_wage * grat_value
        #         employee_gratuity_amount = ((daily_wage * 15) * 3) + (
        #                 (rec.employee_gratuity_years - 3) * gratuity_pay_per_year)
        #         rec.employee_gratuity_amount = round(employee_gratuity_amount, 2)
        #     elif (rec.employee_gratuity_years >= 2) and (rec.employee_gratuity_years < 3):
        #         daily_wage = rec.employee_basic_salary / rec.gratiuity_configuration_id.employee_working_days
        #         gratuity_pay_per_year = daily_wage * grat_value
        #         employee_gratuity_amount = gratuity_pay_per_year * rec.employee_gratuity_years
        #         rec.employee_gratuity_amount = round(employee_gratuity_amount, 2)
        #     else:
        #         raise UserError(_("You are not eligible for a Gratuity Settlement now"))
        #     rec.state = 'submit'

    def cancel_gratuity(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            rec.move_id.button_cancel()
            # rec.payroll_transaction_id.state = 'cancel'

    def reset_gratuity(self):
        """ Action for Resetting Gratuity"""
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

            rec.move_id.button_draft()

    def request(self):
        res = super(HRGratuity, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.request_gratuity()
            if rec.emp_clearance_id:
                rec.emp_clearance_id.emp_settlement_id = rec.id
        return res

    def reject(self):
        res = super(HRGratuity, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res

    def check_payslip(self):
        first_day = self.grat_date.replace(day=1)  # 1st day of the month
        last_day = self.grat_date.replace(day=calendar.monthrange(self.grat_date.year, self.grat_date.month)[1])

        # Search for payslip in that month
        payslip = self.env['hr.payslip'].search([
            ('employee_id', '=', self.employee_id.id),
            ('date_from', '>=', first_day),  # Payslip starts before the given period
            ('date_to', '<=', last_day),
            ('company_id', '=', self.company_id.id)], limit=1)
        if not payslip:
            payslip = self.env['hr.payslip'].create({
                'name': f'Payslip {self.employee_id.name} {first_day.strftime("%b %Y")}',
                'employee_id': self.employee_id.id,
                'date_from': first_day,
                'date_to': self.grat_date,
                'company_id': self.company_id.id
            })
        payslip.compute_sheet()
        return payslip


class GratiuityConfiguration(models.Model):
    _name = 'gratuity.config'
    _description = 'Gratuity Configuration'

    name = fields.Char(string="Name", required=True, copy=False)
    type = fields.Selection(
        [('blue_collar', 'Blue Collar'), ('staff', 'Staff')],
        help="Select the Type")
    employee_working_days = fields.Integer(string='Working Days', default=20,
                                           help='Number of working days per month')


class HRGratuityLine(models.Model):
    _name = 'hr.gratuity.line'

    gratuity_id = fields.Many2one('hr.gratuity')
    name = fields.Char(required=True, string='Name')
    amount = fields.Float('amount')


class HrGratuityAlwLine(models.Model):
    _name = 'hr.gratuity.alw.line'

    gratuity_id = fields.Many2one('hr.gratuity')
    name = fields.Char(required=True, string='Name')
    amount = fields.Float('amount')
    category_id = fields.Many2one('hr.salary.rule.category', string='Category')
