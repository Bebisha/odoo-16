# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date, timedelta
from odoo.addons.resource.models.resource import Intervals
from odoo.tools import format_datetime
from datetime import date, timedelta, datetime
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT


class InhTimeoff(models.Model):
    _inherit = 'hr.leave.type'
    _description = 'Inherit Leave Type'

    is_special = fields.Boolean(default=False)
    is_compensation = fields.Boolean(default=False, string="Is Compensation Leave")
    code = fields.Char()
    is_apply_during_probation = fields.Boolean()
    encash = fields.Boolean(string="Allow Encashment", default=False)
    exclude_public_holidays = fields.Boolean(
        string="Exclude Public Holidays",
        default=True,
        help=("If enabled, public holidays are skipped in leave days calculation."),
    )
    encash = fields.Boolean(string="Allow Encashment", default=False)

    grade_ids = fields.Many2many('hr.payroll.structure.type', 'leave_id', string="Available Grades")


class InhLeaveoff(models.Model):
    _inherit = 'hr.leave'
    _description = 'Inherit Leave Type'

    # leave_sub_type = fields.Many2one('hr.leave.type')
    is_special = fields.Boolean(related='holiday_status_id.is_special')
    is_compensation = fields.Boolean(related='holiday_status_id.is_compensation')
    is_second_approver = fields.Boolean(copy=False, compute='compute_second_approver')
    second_approver = fields.Many2many('res.users', string='Second Approver', domain=lambda self: [
        ('groups_id', 'in', self.env.ref('hr_holidays.group_hr_holidays_user').id)], readonly=True)

    # @api.depends('second_approver')
    # def compute_second_approver(self):
    #     self.is_second_approver = False

    def _get_responsible_for_approval(self):
        self.ensure_one()

        responsible = self.env.user

        if self.holiday_type != 'employee':
            return responsible

        if self.validation_type == 'manager' or (self.validation_type == 'both' and self.state == 'confirm'):
            if self.employee_id.leave_manager_id:
                responsible = self.employee_id.leave_manager_id
            elif self.employee_id.parent_id.user_id:
                responsible = self.employee_id.parent_id.user_id
        elif self.validation_type == 'hr' or (self.validation_type == 'both' and self.state == 'validate1'):
            if self.employee_id.second_approver:
                responsible = [approver.id for approver in self.employee_id.second_approver]
            else:
                responsible = self.holiday_status_id.responsible_id

        return responsible

    def activity_update(self):
        to_clean, to_do = self.env['hr.leave'], self.env['hr.leave']
        for holiday in self:
            note = _(
                'New %(leave_type)s Request created by %(user)s',
                leave_type=holiday.holiday_status_id.name,
                user=holiday.create_uid.name,
            )
            if holiday.state == 'draft':
                to_clean |= holiday
            elif holiday.state == 'confirm':
                holiday.activity_schedule(
                    'hr_holidays.mail_act_leave_approval',
                    note=note,
                    user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)
            # elif holiday.state == 'validate1':
            #     if self.employee_id.second_approver:
            #         holiday.activity_feedback(['hr_holidays.mail_act_leave_approval'])
            #         holiday.activity_schedule(
            #             'hr_holidays.mail_act_leave_second_approval',
            #             note=note,
            #             assigned_to=holiday.sudo()._get_responsible_for_approval() or self.env.user.id)
            elif holiday.state == 'validate1':
                if self.employee_id.second_approver:
                    holiday.activity_feedback(['hr_holidays.mail_act_leave_approval'])
                    responsible_users = holiday.sudo()._get_responsible_for_approval()
                    for usr in responsible_users:
                        holiday.activity_schedule(
                            'hr_holidays.mail_act_leave_second_approval',
                            note=note,
                            user_id=usr,
                            assigned_to=responsible_users)

                else:
                    holiday.activity_feedback(['hr_holidays.mail_act_leave_approval'])
                    holiday.activity_schedule(
                        'hr_holidays.mail_act_leave_second_approval',
                        note=note,
                        user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)

            elif holiday.state == 'validate':
                to_do |= holiday
            elif holiday.state == 'refuse':
                to_clean |= holiday
        if to_clean:
            to_clean.activity_unlink(
                ['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])
        if to_do:
            to_do.activity_feedback(
                ['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])

    @api.depends('second_approver', 'is_second_approver')
    def compute_second_approver(self):
        self.is_second_approver = False
        login_user = self.env.user.id

        if self.second_approver:
            if self.state == 'validate1':
                login_user = self.env.user.id
                if login_user in self.second_approver.ids:
                    self.is_second_approver = True
        else:
            if self.holiday_status_id.responsible_id.id == login_user:
                if self.state in ['validate1']:
                    self.is_second_approver = True

    @api.onchange('employee_ids', 'employee_id')
    def onchange_employee(self):
        self.second_approver = False
        approver = []
        employee = self.employee_id
        if self.employee_ids:
            employee = self.employee_ids
        for emp in employee:
            if emp.second_approver:
                for appr in emp.second_approver:
                    approver.append(appr._origin.id)
            self.second_approver = [[6, 0, approver]]

    @api.model
    def create(self, vals):
        request = super(InhLeaveoff, self).create(vals)
        for rec in request:
            if rec.holiday_status_id.is_compensation == True:
                if rec.employee_id.grade_id.id not in rec.holiday_status_id.grade_ids.ids:
                    raise ValidationError(
                        _("You can't Create this type of leave request, which is not siutable for your grade."))
        return request

    def _get_number_of_days(self, date_from, date_to, employee_id):
        if self.holiday_status_id.exclude_public_holidays or not self.holiday_status_id:
            instance = self.with_context(
                employee_id=employee_id, exclude_public_holidays=True
            )
        else:
            instance = self
        return super(InhLeaveoff, instance)._get_number_of_days(
            date_from, date_to, employee_id
        )

        # @api.onchange('holiday_status_id')
        # def check_spacial(self):
        #     if self.holiday_status_id :
        #         if self.holiday_status_id.code == 'SP':
        #             self.is_special = True
        #         else:
        #             self.is_special = False

        # @api.constrains('holiday_status_id')
        # def _check_leave_sub_type_dtls(self):
        #     """Checking special leave subcategory conditions"""

        # if self.holiday_status_id.code == 'MF':
        #     if not (self.employee_id.marital == 'married' and self.employee_id.gender == 'female'):
        #         raise ValidationError(_('Applicable only for married female employees'))
        # elif self.holiday_status_id.code == 'HP':
        #     if not (self.employee_id.is_hajj_performed == False and self.employee_id.religion == 'islam'):
        #         raise ValidationError(_('Applicable only for Islamic religion and applicable only once'))
        # elif self.holiday_status_id.code == 'EH':
        #     if not (self.employee_id.marital == 'married' and self.employee_id.religion == 'islam' and self.employee_id.gender == 'female'):
        #             raise ValidationError(_('Applicable only for islamic married female employees'))
        """Checking prbation period"""
        # if not self.holiday_status_id.is_apply_during_probation:
        #     if not self.employee_id.date_of_accession:
        #         raise ValidationError(_('No accession date found for this employee'))
        #     elif not (self.employee_id.probation_period_duration and self.employee_id.probation_period_type):
        #         raise ValidationError(_('Configure probation details'))
        #     else:
        #         days = 0
        #         if self.employee_id.probation_period_type == 'days':
        #             days =  self.employee_id.probation_period_duration
        #         elif self.employee_id.probation_period_type == 'weeks':
        #             days =  self.employee_id.probation_period_duration * 7
        #         elif self.employee_id.probation_period_type == 'months':
        #             days =  self.employee_id.probation_period_duration * 30
        #         elif self.employee_id.probation_period_type == 'years':
        #             days =  self.employee_id.probation_period_duration * 365
        #         probation_end_date =  self.employee_id.date_of_accession + timedelta(days=days)
        #         if probation_end_date > self.request_date_from:
        #             raise ValidationError(_('This leave is not applicable during probation period'))

    def action_reject(self):
        """Timeoff Reject popup"""
        created_popup = self.env['timeoff.reject.notification'].create({}).id
        return {
            'name': _('Reject Timeoff..!'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'view_type': 'form',
            'res_model': 'timeoff.reject.notification',
            'res_id': created_popup,
            'views': [(self.env.ref('kg_awjs_timeoff.view_timeoff_rej').id, 'form')],
            'view_id': self.env.ref('kg_awjs_timeoff.view_timeoff_rej').id,
            'target': 'new'
        }

    def action_validate(self):
        """Updating hajj performance status"""
        if self.holiday_status_id.code == 'HP':
            if self.employee_id.is_hajj_performed == True:
                raise ValidationError(_('Already approved a leave for hajj performance'))
            else:
                self.employee_id.is_hajj_performed = True
        return super(InhLeaveoff, self).action_validate()

    def action_refuse(self):
        """Updating hajj performance status"""
        if self.holiday_status_id.code == 'HP':
            self.employee_id.is_hajj_performed = False
        return super(InhLeaveoff, self).action_refuse()


class HrStructureType(models.Model):
    _inherit = 'hr.payroll.structure.type'
    _description = 'Employee grade updations'

    leave_id = fields.Many2one('hr.leave.type', 'Leave Type')


class Payroll(models.Model):
    _inherit = 'hr.payslip'
    _description = 'Employee payslip updation for leave encash'

    def compute_sheet(self):
        """Including  overtime details in payslip"""
        res = super(Payroll, self).compute_sheet()
        if self.employee_id:
            date_frm = datetime.strptime((self.date_from).strftime('%Y-%m-%d %H:%M:%S'),
                                         DEFAULT_SERVER_DATETIME_FORMAT).date()
            date_to = datetime.strptime((self.date_to).strftime('%Y-%m-%d %H:%M:%S'),
                                        DEFAULT_SERVER_DATETIME_FORMAT).date()
            encash_ids = self.env['combo.encash'].search(
                [('employee_id', '=', self.employee_id.id), ('date', '>=', date_frm),
                 ('state', '=', 'finance_approval'),
                 ('date', '<=', date_to)], order='date asc')
            amount = 0
            if encash_ids:
                for data in encash_ids:
                    amount += data.total_wage
                append_data = []
                if amount > 0.0:
                    normal_type = self.env['hr.payslip.input.type'].search([('code', '=', 'LEAVE/SALARY')], limit=1)
                    append_data.append((0, 0, {'input_type_id': normal_type.id, 'amount': amount,
                                               'name': 'Leave Encash'}))
                    self.update({'input_line_ids': append_data})
        return res
