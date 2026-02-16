from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class HrBonus(models.Model):
    _name = 'hr.bonus'
    _description = 'Bonus Request'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string="Name", required=True)
    company_id = fields.Many2one('res.company', string="Company",
                                 default=lambda self: self.env.user.company_id, readonly=True,
                                 help="Login user Company")
    notes = fields.Html(string="Description")
    request_date = fields.Date(string="Request Date", default=fields.Date.today())
    date = fields.Date(string="Effective Date", default=fields.Date.today())
    bonus_amount = fields.Float(string="Bonus Amount", required=True)
    percentage = fields.Float(string="Percentage To Apply")
    profit_amount = fields.Float(string="Profit Amount")
    type = fields.Selection([('salary', 'Salary'), ('profit', 'Profit')], string='Type')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Validate'),
        ('confirm', 'Confirmed'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    employee_ids = fields.Many2many('hr.employee',
                                    string='Employees', help="Employee's which want to get this Bonus", required=True)
    department_id = fields.Many2one('hr.department', string='Department')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    bonus_line_ids = fields.One2many('bonus.line', 'bonus_line_id', string='Lines')
    payroll_transaction_ids = fields.Many2many('payroll.transaction', 'payroll_transaction_ids_rel',
                                              string='Payroll Transaction', copy=False)
    desc = fields.Text(required=True, string="Description")

    def request_bonus(self):
        """ Action for Requesting Bonus"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            bonus_salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.bonus_sal_rule_id')
            if not bonus_salary_rule_id:
                raise ValidationError(_("Please configure a Salary Rule for Employee Bonus in the settings."))
            for emp in rec.employee_ids:
                vals = {
                    'employee_id': emp.id,
                    'salary_rule_id': int(bonus_salary_rule_id),
                    'amount': rec.bonus_amount,
                    'date': rec.request_date,
                    'effective_date': rec.date,
                    'notes': rec.desc,
                    'state': 'approve',
                    'emp_bonus_id': rec.id,
                    'ref': self.name,
                    'is_req_for_approval': False
                }
                payroll_transaction = self.env['payroll.transaction'].create(vals)
                rec.payroll_transaction_ids |= payroll_transaction
            rec.state = 'confirm'

    def cancel_bonus(self):
        """ Action for cancelling Bonus"""
        for rec in self:
            rec.state = 'cancel'

    @api.onchange('department_id')
    def _onchange_related_employee(self):
        department = self.department_id
        members = department.member_ids
        existing_employees = self.employee_ids
        new_employees = (members - existing_employees).filtered(lambda emp: emp.id not in existing_employees.ids)
        self.employee_ids += new_employees

    @api.onchange('employee_ids')
    def _onchange_employee(self):
        self.bonus_line_ids = False
        line_vals = []
        emp_list = []
        for record in self.bonus_line_ids.employee_id:
            emp_list.append(record.id)
        total_employees = len(self.employee_ids)
        if total_employees:
            for rec in self:
                employee = rec.employee_ids.ids
                profit_amt = rec.profit_amount
                bonus_amount_per_employee = profit_amt / total_employees
                for emp in employee:
                    emp_contract = self.env['hr.contract'].search(
                        [('employee_id', '=', emp), ('state', 'in', ['open', 'probation'])])
                    basic_wage = 0.0
                    for emp_rec in emp_contract:
                        basic_wage = emp_rec.wage if emp_rec else 0.0
                    bonus_amount_applicable = basic_wage * rec.percentage
                    if emp not in emp_list:
                        line_vals.append((0, 0, {
                            'employee_id': emp,
                            'bonus_amount': bonus_amount_per_employee if rec.type == 'profit' else bonus_amount_applicable,
                            'basic_wage': basic_wage if rec.type != 'profit' else False,
                            'percentage_to_apply': rec.percentage if rec.type != 'profit' else False,
                        }))
                    else:
                        existing_line = self.bonus_line_ids.filtered(lambda line: line.employee_id.id == emp)
                        line_vals.append((1, existing_line.id, {
                            'bonus_amount': bonus_amount_per_employee,
                        }))
                rec.bonus_line_ids = line_vals

    def request(self):
        res = super(HrBonus, self).request()
        for rec in self:
            if rec.bonus_amount <= 0:
                raise ValidationError(_('The bonus amount must be greater than zero. Please enter a valid amount.'))
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def approve(self):
        res = super(HrBonus, self).approve()
        for rec in self:
            if rec.is_req_for_approval:
                raise ValidationError(_("Please submit a request for approval before proceeding with approval."))
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.request_bonus()
        return res

    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

    def reject(self):
        res = super(HrBonus, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res

    def cancel(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False


class BonusLine(models.Model):
    _name = 'bonus.line'

    employee_id = fields.Many2one('hr.employee', string='Employee')
    basic_wage = fields.Float(string='Basic Wage')
    bonus_amount = fields.Float(string='Bonus Amount Applicable')
    percentage_to_apply = fields.Float(string='Percentage To Apply')
    bonus_line_id = fields.Many2one('hr.bonus', string='Bonus Line')
