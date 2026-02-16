from odoo import models, fields, api, _
from odoo.tools.populate import compute
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
from datetime import timedelta
from datetime import datetime, date


class LeaveEncashment(models.Model):
    _name = 'leave.encashment'
    _description = 'Leave Encashment'
    _inherit = ['approval.mixin', 'mail.thread']

    def _default_holiday_status_id(self):
        if self.user_has_groups('hr_holidays.group_hr_holidays_user'):
            domain = [('has_valid_allocation', '=', True), ('requires_allocation', '=', 'yes')]
        else:
            domain = [('has_valid_allocation', '=', True), ('requires_allocation', '=', 'yes'),
                      ('employee_requests', '=', 'yes')]
        return self.env['hr.leave.type'].search(domain, limit=1)

    def _domain_holiday_status_id(self):
        if self.user_has_groups('hr_holidays.group_hr_holidays_user'):
            return [('requires_allocation', '=', 'yes')]
        return [('employee_requests', '=', 'yes')]

    # @api.depends('accrual_plan_id')
    def _compute_holiday_status_id(self):
        default_holiday_status_id = None
        for holiday in self:
            if not holiday.holiday_status_id:
                if not default_holiday_status_id:
                    default_holiday_status_id = self._default_holiday_status_id()
                holiday.holiday_status_id = default_holiday_status_id

    name = fields.Char(string="Name", default='New')
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True)
    no_of_days = fields.Float(string="Available Allocation", compute='_compute_no_of_days', store=True)
    amount = fields.Float(string="Amount", compute='_compute_amount')
    date = fields.Date(string="Date", required=True)
    to_date = fields.Date(string="To Date", compute='_compute_to_date')
    notes = fields.Text(required=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    company_id = fields.Many2one('res.company', "Company", default=lambda self: self.env.company,
                                 required=True)
    leave_days = fields.Float(string="Leaves to Encash")
    time_off_id = fields.Many2one('hr.leave', string="Time Off")
    holiday_status_id = fields.Many2one(
        "hr.leave.type", compute='_compute_holiday_status_id', store=True, string="Time Off Type", required=True,
        readonly=False,
        states={'cancel': [('readonly', True)], 'refuse': [('readonly', True)], 'validate1': [('readonly', True)],
                'validate': [('readonly', True)]},
        domain=_domain_holiday_status_id,
        default=_default_holiday_status_id)
    allocation_id = fields.Many2one('hr.leave.allocation', string="Allocation")

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            company = self.env.company
            for vals in vals_list:
                if company.real_estate:
                    sequence_code = 'leave.encashment.seq.real'
                elif company.dunlop:
                    sequence_code = 'leave.encashment.seq.dunlop'
                elif company.transport:
                    sequence_code = 'leave.encashment.seq.transport'
                elif company.travel_tourism:
                    sequence_code = 'leave.encashment.seq.travel_tourism'
                elif company.head_quarters:
                    sequence_code = 'leave.encashment.seq.head_quarters'
                else:
                    sequence_code = 'leave.encashment.seq'
            vals['name'] = self.env['ir.sequence'].next_by_code(sequence_code)
        return super(LeaveEncashment, self).create(vals_list)
    #
    # @api.depends('employee_id', 'date', 'holiday_status_id')
    # def _compute_no_of_days(self):
    #     for rec in self:
    #         total_allocated_leaves = 0
    #         total_taken_leaves = 0
    #         if rec.date:
    #             year = rec.date.year
    #         else:
    #             year = date.today().year
    #         start_date = date(year, 1, 1)
    #         end_date = date(year, 12, 31)
    #         leave_allocations = self.env['hr.leave.allocation'].search([
    #             ('employee_id', '=', rec.employee_id.id),
    #             ('date_from', '>=', start_date),
    #             ('date_to', '<=', end_date),
    #             ('holiday_status_id', '=', rec.holiday_status_id.id),
    #             ('state', '=', 'validate')
    #         ])
    #
    #         total_allocated_leaves = sum(leave_allocations.mapped('number_of_days'))
    #         leave_requests = self.env['hr.leave'].search([
    #             ('employee_id', '=', rec.employee_id.id), ('request_date_from', '>=', start_date),
    #             ('request_date_to', '<=', end_date), ('holiday_status_id', '=', rec.holiday_status_id.id),
    #             ('state', '=', 'validate'), ('holiday_status_id.allow_leave_encashment', '=', True)])
    #         total_taken_leaves = sum(leave_requests.mapped('number_of_days'))
    #         rec.no_of_days = total_allocated_leaves - total_taken_leaves
    #         if not rec.leave_days:
    #             rec.leave_days = rec.no_of_days

    @api.depends('employee_id', 'date', 'holiday_status_id')
    def _compute_no_of_days(self):
        """ compute function to calculate the leave balance """
        for rec in self:
            if rec.date:
                current_year = rec.date.year
            else:
                current_year = date.today().year
            start_of_year = datetime(current_year, 1, 1)
            end_of_year = datetime(current_year, 12, 31)
            hr_leave_allocation_id = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', rec.employee_id.id),
                ('holiday_status_id', '=', rec.holiday_status_id.id),
                ('state', '=', 'validate'),
                '|',
                ('date_from', '>=', start_of_year),
                '&',
                ('date_to', '=', False),
                ('date_from', '>=', start_of_year)
            ], limit=1)
            # ('date_from', '>=', start_of_year),
            # ('date_to', '<=', end_of_year),
            hr_leave_id = self.env['hr.leave'].search(
                [('employee_id', '=', rec.employee_id.id), ('holiday_status_id', '=', rec.holiday_status_id.id),
                 ('state', 'in', ['validate', 'validate1']), ('request_date_from', '>=', start_of_year),
                 ('request_date_to', '<=', end_of_year)])
            if hr_leave_allocation_id:
                print(hr_leave_allocation_id,"hr_leave_allocation_id")
                rec.allocation_id = hr_leave_allocation_id.id
                if hr_leave_id:
                    leave_total = sum(hr_leave_allocation_id.mapped('number_of_days'))
                    balance_leave = leave_total - sum(hr_leave_id.mapped('number_of_days'))
                    rec.no_of_days = balance_leave
                else:
                    rec.no_of_days = sum(hr_leave_allocation_id.mapped('number_of_days'))
            else:
                rec.no_of_days = 0.0

            if not rec.leave_days:
                rec.leave_days = rec.no_of_days


    @api.depends('date', 'leave_days')
    def _compute_to_date(self):
        for rec in self:
            if rec.no_of_days and rec.date:
                rec.to_date = rec.date + timedelta(days=rec.leave_days)
            else:
                rec.to_date = False

    @api.depends('employee_id', 'leave_days')
    def _compute_amount(self):
        for rec in self:
            if rec.company_id.allow_probation_benefits:
                states = ['open', 'probation']
            else:
                states = ['open']
            running_cont = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)[:1]
            per_day_amt = running_cont.wage / 30
            rec.amount = per_day_amt * rec.leave_days if running_cont else 0

    def request(self):
        res = super(LeaveEncashment, self).request()
        for rec in self:
            rec.state = 'validate'
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(LeaveEncashment, self).approve()
        for rec in self:
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                # time_off = self.env['hr.leave'].create({
                #     'name': 'Encashment Leave',
                #     'employee_id': self.employee_id.id,
                #     'holiday_status_id': rec.holiday_status_id.id,
                #     'request_date_from': self.date,
                #     'request_date_to': self.to_date,
                #     'date_from': self.date,
                #     'date_to': self.date,
                #     'number_of_days': self.leave_days,
                # })
                # time_off.action_approve()
                # time_off.action_validate()
                # rec.time_off_id = time_off.id
                if rec.allocation_id:
                    encashment = [(0, 0, {
                        'leave_encashement_id': rec.id,
                        'encashed_days': rec.leave_days,
                        'state':'approve',

                    })]
                    rec.allocation_id.encashed_leave_ids = encashment
                rec.state = 'approve'
        return res

    def cancel_le(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            if rec.time_off_id:
                rec.time_off_id.action_refuse()
                rec.time_off_id.action_draft()
                rec.time_off_id.unlink()
                rec.time_off_id = False

            # return {
            #     'name': _('Cancel Time Off'),
            #     'type': 'ir.actions.act_window',
            #     'target': 'new',
            #     'res_model': 'hr.holidays.cancel.leave',
            #     'view_mode': 'form',
            #     'views': [[False, 'form']],
            #     'context': {
            #         'default_leave_id': self.time_off_id.id,
            #     }
            # }

    def reset_to_draft_le(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

    @api.onchange('leave_days')
    def onchange_leave_days(self):
        if self.leave_days > self.no_of_days:
            raise ValidationError(_("You cannot request more leave days than the allocated entitlement"))


class HrLeaveAllocation(models.Model):
    _inherit = 'hr.leave.allocation'

    encashed_leave_ids = fields.One2many('encashed.leaves', 'allocation_id')


class EncashedLeaves(models.Model):
    _name = 'encashed.leaves'

    allocation_id = fields.Many2one('hr.leave.allocation')
    leave_encashement_id = fields.Many2one('leave.encashment')
    encashed_days = fields.Float('Encashed Days')
    state = fields.Selection(
        [('draft', 'Draft'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        readonly=True, tracking=True, default='draft')