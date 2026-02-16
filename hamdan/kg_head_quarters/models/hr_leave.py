from email.policy import default

from odoo import fields, models, api, tools, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import format_date
from pytz import timezone, UTC
from datetime import datetime, timedelta, time


class HRLeave(models.Model):
    _inherit = 'hr.leave'

    # To avoid contraints error, overriding _sql_constraints and add branch_id
    _sql_constraints = [
        ('type_value',
         "CHECK((holiday_type='employee' AND (employee_id IS NOT NULL OR multi_employee IS TRUE)) or "
         "(holiday_type='company' AND mode_company_id IS NOT NULL) or "
         "(holiday_type='category' AND category_id IS NOT NULL) or "
         "(holiday_type='branch' AND branch_id IS NOT NULL) or "
         "(holiday_type='department' AND department_id IS NOT NULL) )",
         "The employee, department, company or employee category of this request is missing. Please make sure that your user login is linked to an employee."),
        ('date_check2', "CHECK ((date_from <= date_to))", "The start date must be anterior to the end date."),
        ('duration_check', "CHECK ( number_of_days >= 0 )",
         "If you want to change the number of days you should use the 'period' mode"),
    ]

    # @api.model
    # def default_to_location(self):
    #     employee = self.employee_id if self.employee_id else self.env.user.employee_id
    #     return employee.eligible_sector.id

    @api.depends('employee_id')
    def compute_from_to_location(self):
        # employee = self.employee_ids
        for rec in self:
            employee = rec.employee_id
            if employee:
                rec.from_location = employee.from_location.id
                rec.to_location = employee.eligible_sector.id
            else:
                rec.from_location = False
                rec.to_location = False

    leaving_date = fields.Date("Leaving Date", readonly=False)
    from_location = fields.Many2one("travel.location", string='From location', compute='compute_from_to_location',
                                    readonly=False,
                                    store=True, )
    to_location = fields.Many2one("travel.location", string='To location', compute='compute_from_to_location',
                                  store=True, readonly=False)
    annual_leave = fields.Boolean(related="holiday_status_id.annual_leave")
    business_trip_leave = fields.Boolean(related="holiday_status_id.business_trip_leave")
    travel_ticket_id = fields.Many2one('hr.travel.ticket')
    mode_of_travel = fields.Selection(
        [("one_way", "One Way"), ("round_trip", "Round Trip"), ('multi_city', 'Multi city')],
        string="Mode Of Travel",
        default="round_trip",
        tracking=True, help='Mode Of Travel', related='travel_ticket_id.mode_of_travel')

    holiday_type = fields.Selection(
        selection_add=[('branch', 'By Branch')],
        ondelete={'branch': 'cascade'})
    branch_id = fields.Many2one('res.branch', string="Branch")
    employee_count = fields.Integer(compute='compute_employee_count')

    @api.depends('employee_ids')
    def compute_employee_count(self):
        for rec in self:
            rec.employee_count = len(rec.employee_ids)

    def name_get(self):
        """Overriding name_get function to add branch name when holiday-type is By Branch"""
        res = []
        for leave in self:
            user_tz = timezone(leave.tz)
            date_from_utc = leave.date_from and leave.date_from.astimezone(user_tz).date()
            date_to_utc = leave.date_to and leave.date_to.astimezone(user_tz).date()
            if self.env.context.get('short_name'):
                if leave.leave_type_request_unit == 'hour':
                    res.append((leave.id, _("%s : %.2f hours") % (
                        leave.name or leave.holiday_status_id.name, leave.number_of_hours_display)))
                else:
                    res.append((leave.id, _("%s : %.2f days") % (
                        leave.name or leave.holiday_status_id.name, leave.number_of_days)))
            else:
                if leave.holiday_type == 'company':
                    target = leave.mode_company_id.name
                elif leave.holiday_type == 'department':
                    target = leave.department_id.name
                elif leave.holiday_type == 'category':
                    target = leave.category_id.name
                elif leave.holiday_type == 'branch':
                    target = leave.branch_id.name
                elif leave.employee_id:
                    target = leave.employee_id.name

                else:
                    target = ', '.join(leave.employee_ids.mapped('name'))
                display_date = format_date(self.env, date_from_utc) or ""
                if leave.leave_type_request_unit == 'hour':
                    if self.env.context.get('hide_employee_name') and 'employee_id' in self.env.context.get('group_by',
                                                                                                            []):
                        res.append((
                            leave.id,
                            _("%(person)s on %(leave_type)s: %(duration).2f hours on %(date)s",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_hours_display,
                              date=display_date,
                              )
                        ))
                    else:
                        res.append((
                            leave.id,
                            _("%(person)s on %(leave_type)s: %(duration).2f hours on %(date)s",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_hours_display,
                              date=display_date,
                              )
                        ))
                else:
                    if leave.number_of_days > 1 and date_from_utc and date_to_utc:
                        display_date += ' / %s' % format_date(self.env, date_to_utc) or ""
                    if not target or self.env.context.get(
                            'hide_employee_name') and 'employee_id' in self.env.context.get('group_by', []):
                        res.append((
                            leave.id,
                            _("%(leave_type)s: %(duration).2f days (%(start)s)",
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_days,
                              start=display_date,
                              )
                        ))
                    else:
                        res.append((
                            leave.id,
                            _("%(person)s on %(leave_type)s: %(duration).2f days (%(start)s)",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_days,
                              start=display_date,
                              )
                        ))
        return res

    # @api.depends('holiday_type')
    # def _compute_from_holiday_type(self):
    #     """Overriding _compute_from_holiday_type function to add branch_id"""
    #     allocation_from_domain = self.env['hr.leave.allocation']
    #     if (self._context.get('active_model') == 'hr.leave.allocation' and
    #             self._context.get('active_id')):
    #         allocation_from_domain = allocation_from_domain.browse(self._context['active_id'])
    #     for holiday in self:
    #         if holiday.holiday_type == 'employee':
    #             if not holiday.employee_ids:
    #                 if allocation_from_domain:
    #                     holiday.employee_ids = allocation_from_domain.employee_id
    #                     holiday.holiday_status_id = allocation_from_domain.holiday_status_id
    #                 else:
    #                     # This handles the case where a request is made with only the employee_id
    #                     # but does not need to be recomputed on employee_id changes
    #                     holiday.employee_ids = holiday.employee_id or self.env.user.employee_id
    #             holiday.mode_company_id = False
    #             holiday.category_id = False
    #         elif holiday.holiday_type == 'company':
    #             holiday.employee_ids = False
    #             if not holiday.mode_company_id:
    #                 holiday.mode_company_id = self.env.company.id
    #             holiday.category_id = False
    #         elif holiday.holiday_type == 'department':
    #             holiday.employee_ids = False
    #             holiday.mode_company_id = False
    #             holiday.category_id = False
    #         elif holiday.holiday_type == 'category':
    #             holiday.employee_ids = False
    #             holiday.mode_company_id = False
    #         elif holiday.holiday_type == 'branch':
    #             holiday.employee_ids = False
    #             holiday.mode_company_id = False
    #             holiday.category_id = False
    #         else:
    #             holiday.employee_ids = self.env.context.get(
    #                 'default_employee_id') or holiday.employee_id or self.env.user.employee_id

    def action_validate(self):
        """Overriding action_validate function to add employees when holiday-type is By Branch"""
        current_employee = self.env.user.employee_id
        leaves = self._get_leaves_on_public_holiday()
        if leaves:
            raise ValidationError(
                _('The following employees are not supposed to work during that period:\n %s') % ','.join(
                    leaves.mapped('employee_id.name')))

        if any(holiday.state not in ['confirm', 'validate1'] and holiday.validation_type != 'no_validation' for holiday
               in self):
            raise UserError(_('Time off request must be confirmed in order to approve it.'))

        self.write({'state': 'validate'})

        leaves_second_approver = self.env['hr.leave']
        leaves_first_approver = self.env['hr.leave']

        for leave in self:
            if leave.validation_type == 'both':
                leaves_second_approver += leave
            else:
                leaves_first_approver += leave

            if leave.holiday_type != 'employee' or \
                    (leave.holiday_type == 'employee' and len(leave.employee_ids) > 1):
                if leave.holiday_type == 'employee':
                    employees = leave.employee_ids
                elif leave.holiday_type == 'category':
                    employees = leave.category_id.employee_ids
                elif leave.holiday_type == 'company':
                    employees = self.env['hr.employee'].search([('company_id', '=', leave.mode_company_id.id)])
                elif leave.holiday_type == 'branch':
                    employees = self.env['hr.employee'].search([('branch_id', '=', leave.branch_id.id)])
                else:
                    employees = leave.department_id.member_ids

                conflicting_leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True
                ).search([
                    ('date_from', '<=', leave.date_to),
                    ('date_to', '>', leave.date_from),
                    ('state', 'not in', ['cancel', 'refuse']),
                    ('holiday_type', '=', 'employee'),
                    ('employee_id', 'in', employees.ids)])

                if conflicting_leaves:
                    # YTI: More complex use cases could be managed in master
                    if leave.leave_type_request_unit != 'day' or any(
                            l.leave_type_request_unit == 'hour' for l in conflicting_leaves):
                        if leave.holiday_type != 'branch':
                            raise ValidationError(_('You can not have 2 time off that overlaps on the same day.'))

                    # keep track of conflicting leaves states before refusal
                    target_states = {l.id: l.state for l in conflicting_leaves}
                    conflicting_leaves.action_refuse()
                    split_leaves_vals = []
                    for conflicting_leave in conflicting_leaves:
                        if conflicting_leave.leave_type_request_unit == 'half_day' and conflicting_leave.request_unit_half:
                            continue

                        # Leaves in days
                        if conflicting_leave.date_from < leave.date_from:
                            before_leave_vals = conflicting_leave.copy_data({
                                'date_from': conflicting_leave.date_from.date(),
                                'date_to': leave.date_from.date() + timedelta(days=-1),
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            before_leave = self.env['hr.leave'].new(before_leave_vals)
                            before_leave._compute_date_from_to()

                            # Could happen for part-time contract, that time off is not necessary
                            # anymore.
                            # Imagine you work on monday-wednesday-friday only.
                            # You take a time off on friday.
                            # We create a company time off on friday.
                            # By looking at the last attendance before the company time off
                            # start date to compute the date_to, you would have a date_from > date_to.
                            # Just don't create the leave at that time. That's the reason why we use
                            # new instead of create. As the leave is not actually created yet, the sql
                            # constraint didn't check date_from < date_to yet.
                            if before_leave.date_from < before_leave.date_to:
                                split_leaves_vals.append(before_leave._convert_to_write(before_leave._cache))
                        if conflicting_leave.date_to > leave.date_to:
                            after_leave_vals = conflicting_leave.copy_data({
                                'date_from': leave.date_to.date() + timedelta(days=1),
                                'date_to': conflicting_leave.date_to.date(),
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            after_leave = self.env['hr.leave'].new(after_leave_vals)
                            after_leave._compute_date_from_to()
                            # Could happen for part-time contract, that time off is not necessary
                            # anymore.
                            if after_leave.date_from < after_leave.date_to:
                                split_leaves_vals.append(after_leave._convert_to_write(after_leave._cache))

                    split_leaves = self.env['hr.leave'].with_context(
                        tracking_disable=True,
                        mail_activity_automation_skip=True,
                        leave_fast_create=True,
                        leave_skip_state_check=True
                    ).create(split_leaves_vals)

                    split_leaves.filtered(lambda l: l.state in 'validate')._validate_leave_request()

                values = leave._prepare_employees_holiday_values(employees)
                leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True,
                    no_calendar_sync=True,
                    leave_skip_state_check=True,
                    # date_from and date_to are computed based on the employee tz
                    # If _compute_date_from_to is used instead, it will trigger _compute_number_of_days
                    # and create a conflict on the number of days calculation between the different leaves
                    leave_compute_date_from_to=True,
                ).create(values)

                leaves._validate_leave_request()

        leaves_second_approver.write({'second_approver_id': current_employee.id})
        leaves_first_approver.write({'first_approver_id': current_employee.id})

        employee_requests = self.filtered(lambda hol: hol.holiday_type == 'employee')
        employee_requests._validate_leave_request()
        if not self.env.context.get('leave_fast_create'):
            employee_requests.filtered(lambda holiday: holiday.validation_type != 'no_validation').activity_update()
        return True

    def action_approve(self):
        res = super(HRLeave, self).action_approve()
        for rec in self:
            if rec.holiday_type == 'employee' and (rec.annual_leave or rec.business_trip_leave):
                # employee_id = rec.employee_ids
                for employee_id in rec.employee_ids:
                    to_location = rec.to_location
                    if rec.employee_count > 1:
                        to_location = rec.employee_id.eligible_sector
                    if rec.annual_leave:
                        allowance = employee_id.travel_allowance
                    elif rec.business_trip_leave:
                        allowance = employee_id.business_allowance
                    ticket = self.env['hr.travel.ticket'].create({
                        'employee_id': employee_id.id,
                        'employee_manager_id': employee_id.parent_id.id,
                        'employee_dept_id': employee_id.department_id.id,
                        'company_id': employee_id.company_id.id,
                        'requesting_date': rec.leaving_date,
                        'travel_sector': to_location.id,
                        'ticket_allowance': allowance,
                        'leave_id': rec.id
                    })
                    self.travel_ticket_id = ticket.id
        return res

    def action_draft(self):
        res = super(HRLeave, self).action_draft()
        # ticket = self.env['hr.travel.ticket'].search([('leave_id', '=', self.id)])
        for rec in self:
            rec.travel_ticket_id.with_context(force_delete=True).unlink()
        return res

    def action_cancel(self):
        res = super(HRLeave, self).action_cancel()
        for rec in self:
            rec.travel_ticket_id.cancel_ticket()
        return res

    def check_last_time_off(self):
        res = []
        records = self.env['hr.leave'].search([], order='id desc', limit=1)
        for rec in records:
            holiday_status = rec.holiday_status_id.name
            date_from = rec.request_date_from
            date_to = rec.date_to
            joining = self.env['employee.duty.joining'].search([('leave_id', '=', rec.holiday_status_id.id),
                                                                ('company_id', '=', rec.env.user.company_id.id),
                                                                ('employee_id', 'in', rec.employee_ids.ids),
                                                                ('state', '=', 'approved'),
                                                                ('date', '>=', rec.date_to)], limit=1,
                                                               order="date asc")
            d_o_j_after_leave = joining.date
            res.append({'holiday_status': holiday_status,
                        'date_from': date_from,
                        'date_to': date_to,
                        'd_o_j_after_leave': d_o_j_after_leave
                        })

        return res


class HRLeaveType(models.Model):
    _inherit = "hr.leave.type"

    annual_leave = fields.Boolean()
    business_trip_leave = fields.Boolean()
    absence = fields.Boolean(default=False)
    allow_leave_encashment = fields.Boolean(default=False,string='Allow  Leave Encashment')

    # @api.constrains('annual_leave', 'business_trip_leave')
    # def constrain_leave(self):
    #     annual = self.search_count([('annual_leave', '=', True)])
    #     business = self.search_count([('business_trip_leave', '=', True)])
    #     if (annual > 1) or (business > 1):
    #         raise ValidationError(_("Leave type of this nature is already created.."))
