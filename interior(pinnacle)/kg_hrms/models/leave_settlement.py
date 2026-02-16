from odoo import fields, models, api, _
from datetime import datetime, date
from odoo.exceptions import UserError, ValidationError


class LeaveSettlement(models.Model):
    _name = 'leave.settlement'

    name = fields.Char()
    employee_id = fields.Many2one('hr.employee')
    date_joinng = fields.Date()
    last_vacation = fields.Date()
    last_working_day = fields.Date()
    leave_period_start = fields.Date(required=True)
    leave_period_end = fields.Date(required=True)
    no_days = fields.Float(compute='get_days')
    leave_due = fields.Float(compute='get_leave_due')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('done', 'Done'),
        ('cancel', 'Cancel')], default='draft', string="State")
    settlement_line_ids = fields.One2many('leave.settlement.line', 'settlement_id')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company.id)
    leave_request_id = fields.Many2one('hr.leave', required=True, copy=False)
    payslip_id = fields.Many2one("hr.payslip", copy=False)
    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.user.company_id.currency_id)
    basic_salary = fields.Monetary(related='payslip_id.net_wage', copy=False)

    @api.constrains('leave_request_id')
    def check_leave_request_id(self):
        for rec in self:
            rqst = self.env['leave.settlement'].search(
                [('leave_request_id', '=', self.leave_request_id.id), ('id', '!=', self.id), ('state', '!=', 'cancel')])
            if len(rqst) > 0:
                raise ValidationError(_("Leave Request already selected in some other settlement"))

    @api.constrains('leave_period_start', 'leave_period_end')
    def check_date(self):
        for rec in self:
            if rec.leave_period_start < date.today() or rec.leave_period_start < date.today():
                raise ValidationError(
                    _("Previous date selected"))

    # @api.constrains('leave_period_start', 'leave_period_end')
    # def check_date(self):
    #     for rec in self:
    #         if rec.leave_period_start < date.today() or rec.leave_period_end < date.today():
    #             raise ValidationError(_("Previous date selected"))

    @api.depends('last_vacation', 'last_working_day')
    def get_leave_due(self):
        for rec in self:
            if rec.last_vacation and rec.last_working_day:
                days_diff = (rec.last_working_day - rec.last_vacation).days
                rec.leave_due = days_diff / 365 * 12 * 2.5
            else:
                rec.leave_due = 0
            leave_line = rec.settlement_line_ids.search([('name', '=', 'LEAVE SALARY')])
            if len(leave_line) > 0:
                leave_line.day = rec.leave_due
                leave_line.amount = rec.basic_salary

    @api.depends('leave_period_start', 'leave_period_end')
    def get_days(self):
        for rec in self:
            rec.no_days = 0
            if rec.leave_period_start and rec.leave_period_end:
                rec.no_days = (rec.leave_period_end - rec.leave_period_start).days

    def action_confirm(self):
        self.employee_id.prv_last_vacation = self.employee_id.last_vacation
        self.employee_id.last_vacation = self.leave_period_start
        self.state = 'confirm'

    def action_create_payroll(self):
        if not self.employee_id.contract_id:
            raise ValidationError(_("Configure a contract for the employee"))
        if not self.employee_id.contract_id.structure_type_id:
            raise ValidationError(
                _("No salary structure found for the employee contract: '%s'") % self.employee_id.contract_id.name)
        action = self.env.ref("hr_payroll.hr_payslip_action_view_to_pay").sudo().read()[0]
        action["context"] = {'default_settlement_id': self.id, 'default_employee_id': self.employee_id.id,
                             'default_contract_id': self.employee_id.contract_id.id,
                             'default_date_from': self.leave_period_start, 'default_date_to': self.leave_period_end,
                             'default_struct_id': self.employee_id.contract_id.structure_type_id.leave_pay_structure.id}
        action["domain"] = [('settlement_id', '=', self.id), ('state', '!=', 'cancel')]
        return action

    def action_cancel(self):
        self.state = 'cancel'

    def action_view_payslip(self):
        """view payslip"""
        action = self.env.ref("hr_payroll.hr_payslip_action_view_to_pay").sudo().read()[0]
        action["domain"] = [('settlement_id', '=', self.id), ('state', '!=', 'cancel')]
        return action

    @api.onchange('employee_id')
    def onchange_emp(self):
        if self.employee_id:
            self.last_vacation = self.employee_id.last_vacation
            self.date_joinng = self.employee_id.confirmation_date

    @api.onchange('leave_request_id')
    def change_leave_request_id(self):
        if self.leave_request_id:
            self.leave_period_start = self.leave_request_id.request_date_from
            self.leave_period_end = self.leave_request_id.request_date_to
            self.no_days = self.leave_request_id.number_of_days_display


class LeaveSettlementLine(models.Model):
    _name = 'leave.settlement.line'

    name = fields.Char()
    month = fields.Char()
    day = fields.Float()
    amount = fields.Float()
    settlement_id = fields.Many2one('leave.settlement')
