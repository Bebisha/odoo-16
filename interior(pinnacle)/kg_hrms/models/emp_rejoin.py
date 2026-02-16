from odoo import fields, models, api, _
from datetime import datetime, date
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta


class AirTicket(models.Model):
    _name = 'employee.rejoin'

    name = fields.Char(string="Name", default='New', readonly=True, copy=False)
    employee_id = fields.Many2one('hr.employee')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('cancel', 'Cancel')], default='draft', string="State")
    date = fields.Date(default=fields.date.today(), string='Rejoin Date')
    leave_id = fields.Many2one('hr.leave', string="Leave")

    @api.constrains('leave_id')
    def leave_constrains(self):
        if self.leave_id:
            rejoin = self.env['employee.rejoin'].search([('leave_id', '=', self.leave_id.id)])
            if len(rejoin) > 1:
                raise UserError(_("This leave is already linked"))

    @api.onchange('leave_id')
    def onchange_leave_id(self):
        if self.leave_id:
            self.date = self.leave_id.date_to

    @api.model
    def create(self, vals_list):
        vals_list['name'] = self.env['ir.sequence'].next_by_code(
            'rejoin.sequence') or 'New'
        res = super(AirTicket, self).create(vals_list)
        return res

    def action_confirm(self):
        self.state = 'confirm'
        three_month = self.leave_id.request_date_to + relativedelta(months=3)
        if self.date > three_month:
            allocation = self.env['hr.leave.allocation'].create({'name': self.name,
                                                                 'employee_id': self.employee_id.id,
                                                                 'allocation_type': 'regular',
                                                                 'date_from': three_month,
                                                                 'holiday_type': 'employee',
                                                                 'employee_ids': [(6, 0, [self.employee_id.id])],
                                                                 'employee_company_id': self.env.company.id,
                                                                 'mode_company_id': self.env.company.id,
                                                                 'department_id': self.employee_id.department_id.id,
                                                                 'holiday_status_id': self.env.ref(
                                                                     'kg_hrms.holiday_status_an').id})

        else:
            allocation = self.env['hr.leave.allocation'].create({'name': self.name,
                                                                 'employee_id': self.employee_id.id,
                                                                 'allocation_type': 'regular',
                                                                 'date_from': self.date,
                                                                 'holiday_type': 'employee',
                                                                 'employee_ids': [(6, 0, [self.employee_id.id])],
                                                                 'employee_company_id': self.env.company.id,
                                                                 'mode_company_id': self.env.company.id,
                                                                 'department_id': self.employee_id.department_id.id,
                                                                 'holiday_status_id': self.env.ref(
                                                                     'kg_hrms.holiday_status_an').id})
        return True

    def action_cancel(self):
        self.state = 'cancel'
