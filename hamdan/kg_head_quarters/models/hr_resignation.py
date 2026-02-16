# -*- coding: utf-8 -*-
import datetime
from datetime import datetime, timedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES

date_format = "%Y-%m-%d"
RESIGNATION_TYPE = [('resigned', 'Normal Resignation'),
                    ('fired', 'Fired by the company')]


class HrResignation(models.Model):
    _name = 'hr.resignation'
    _description = 'Resignation Request'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'employee_id'

    name = fields.Char(string='Order Reference', required=True, copy=False, readonly=True, index=True,
                       default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string="Employee", default=lambda self: self.env.user.employee_id.id,
                                  help='Name of the employee for whom the request is creating')
    department_id = fields.Many2one('hr.department', string="Department", related='employee_id.department_id',
                                    help='Department of the employee')
    resign_confirm_date = fields.Date(string="Resign Submitted Date",
                                      help='Date on which the request is confirmed by the employee.',
                                      track_visibility="always")
    approved_revealing_date = fields.Date(string="Approved Last Day Of Employee",
                                          help='Date on which the request is confirmed by the manager.',
                                          track_visibility="always")
    joined_date = fields.Date(string="Join Date", store=True, required=True,
                              help='Joining date of the employee.i.e Start date of the first contract')

    expected_revealing_date = fields.Date(string="Last Day of Employee", required=True,
                                          help='Employee requested date on which he is revealing from the company.')
    reason = fields.Text(string="Remarks", required=True, help='Specify reason for leaving the company')
    notice_period = fields.Char(string="Notice Period")
    state = fields.Selection(
        [('draft', 'Draft'), ('confirm', 'Waiting For Approval'), ('approved', 'Approved'), ('cancel', 'Cancelled')],
        string='Status', default='draft', track_visibility="always")
    resignation_type = fields.Selection(selection=RESIGNATION_TYPE, help="Select the type of resignation: normal "
                                                                         "resignation or fired by the company")
    read_only = fields.Boolean(string="check field")
    employee_contract = fields.Char(string="Contract")
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    reason_type_id = fields.Many2one('reason.type', string="Reason Type")
    emp_clearance_count = fields.Integer(compute='_compute_emp_clearance_count')

    # emp_clearance_id = fields.Many2one('employee.clearance')

    def _compute_emp_clearance_count(self):
        for rec in self:
            rec.emp_clearance_count = self.env['employee.clearance'].sudo().search_count(
                [('emp_resignation_id', '=', rec.id)])
            print(rec.emp_clearance_count, "ffffsddddddd")

    @api.onchange('employee_id')
    @api.depends('employee_id')
    def _compute_read_only(self):
        """ Use this function to check weather the user has the permission to change the employee"""
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if res_user.has_group('hr.group_hr_user'):
            self.read_only = True
        else:
            self.read_only = False

    @api.onchange('employee_id')
    def set_join_date(self):
        self.joined_date = self.employee_id.joining_date

    def resignation_action_employee(self):
        """ cron job for resigned employees """
        for rec in self.search([('state', '=', 'confirm')]):
            if rec.expected_revealing_date <= fields.Date.today() and rec.employee_id.active:
                rec.employee_id.active = False

    @api.model_create_multi
    def create(self, vals_list):
        # assigning the sequence for the record
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('hr.resignation') or _('New')
        return super(HrResignation, self).create(vals_list)

    @api.constrains('employee_id')
    def check_employee(self):
        # Checking whether the user is creating leave request of his/her own
        for rec in self:
            if not self.env.user.has_group('hr.group_hr_user'):
                if rec.employee_id.user_id.id and rec.employee_id.user_id.id != self.env.uid:
                    raise ValidationError(_('You cannot create request for other employees'))

    @api.onchange('employee_id')
    @api.depends('employee_id')
    def check_request_existence(self):
        # Check whether any resignation request already exists
        for rec in self:
            if rec.employee_id:
                resignation_request = self.env['hr.resignation'].search_count([('employee_id', '=', rec.employee_id.id),
                                                                               (
                                                                                   'state', 'in',
                                                                                   ['confirm', 'approved'])])
                if resignation_request > 1:
                    raise ValidationError(_('There is a resignation request in confirmed or'
                                            ' approved state for this employee'))
                if rec.employee_id:
                    no_of_contract = self.env['hr.contract'].search(
                        [('employee_id', '=', self.employee_id.id), ('state', '=', 'open')])
                    for contracts in no_of_contract:
                        if contracts.state == 'open':
                            rec.employee_contract = contracts.name
                            rec.notice_period = contracts.notice_days

    @api.constrains('joined_date')
    def _check_dates(self):
        # validating the entered dates
        for rec in self:
            resignation_request = self.env['hr.resignation'].search([('employee_id', '=', rec.employee_id.id),
                                                                     ('state', 'in', ['confirm', 'approved'])])
            if resignation_request:
                raise ValidationError(_('There is a resignation request in confirmed or'
                                        ' approved state for this employee'))

    def confirm_resignation(self):
        if self.joined_date:
            if self.joined_date >= self.expected_revealing_date:
                raise ValidationError(_('Last date of the Employee must be anterior to Joining date'))
            for rec in self:
                rec.state = 'confirm'
                rec.resign_confirm_date = str(datetime.now())
        else:
            raise ValidationError(_('Please set joining date for employee'))

    def cancel_resignation(self):
        for rec in self:
            rec.state = 'cancel'
            rec.is_req_for_approval = False
            emp_clearance = self.env['employee.clearance'].sudo().search([('emp_resignation_id', '=', rec.id)])
            for clearance in emp_clearance:
                clearance.cancel()


    def reject_resignation(self):
        for rec in self:
            rec.state = 'cancel'

    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
            rec.employee_id.active = True
            rec.employee_id.resigned = False
            rec.employee_id.fired = False
            rec.reset()
            rec.is_req_for_approval = True

    def approve_resignation(self):
        for rec in self:
            if rec.expected_revealing_date and rec.resign_confirm_date:
                rec.check_request_existence()
                rec.state = 'approved'
                no_of_contract = self.env['hr.contract'].search(
                    [('employee_id', '=', self.employee_id.id), ('state', '=', 'open')])
                if no_of_contract:
                    for contracts in no_of_contract:
                        if contracts.state == 'open':
                            rec.employee_contract = contracts.name
                            rec.approved_revealing_date = rec.resign_confirm_date + timedelta(
                                days=contracts.notice_days)
                            rec.employee_id.resign_date = rec.expected_revealing_date
                            contracts.state = 'close'
                else:
                    rec.approved_revealing_date = rec.expected_revealing_date
                    rec.employee_id.resign_date = rec.expected_revealing_date
                # Changing state of the employee if resigning today
                if rec.expected_revealing_date <= fields.Date.today() and rec.employee_id.active:
                    rec.employee_id.active = False
                    # Changing fields in the employee table with respect to resignation
                    rec.employee_id.resign_date = rec.expected_revealing_date
                    if rec.resignation_type == 'resigned':
                        rec.employee_id.resigned = True
                    else:
                        rec.employee_id.fired = True
                    # Removing and deactivating user
                    if rec.employee_id.user_id:
                        rec.employee_id.user_id.active = False
                        rec.employee_id.user_id = None
            else:
                raise ValidationError(_('Please enter valid dates.'))

    def update_employee_status(self):
        resignation = self.env['hr.resignation'].search([('state', '=', 'approved')])
        for rec in resignation:
            if rec.expected_revealing_date <= fields.Date.today() and rec.employee_id.active:
                rec.employee_id.active = False
                # Changing fields in the employee table with respect to resignation
                rec.employee_id.resign_date = rec.expected_revealing_date
                if rec.resignation_type == 'resigned':
                    rec.employee_id.resigned = True
                else:
                    rec.employee_id.fired = True
                # Removing and deactivating user
                if rec.employee_id.user_id:
                    rec.employee_id.user_id.active = False
                    rec.employee_id.user_id = None

    def send_email(self):
        email_values = {
            'email_from': self.env.user.work_email,
            'email_to': self.employee_id.work_email,
            'email_cc': self.employee_id.parent_id.work_email
        }
        mail_template = self.env.ref('kg_head_quarters.doc_resignation_confirm_email')
        mail_template.send_mail(self.id, force_send=True, email_values=email_values)

    def request(self):
        res = super(HrResignation, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.confirm_resignation()
        return res

    def approve(self):
        res = super(HrResignation, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.approve_resignation()
        return res

    def emp_clearance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            # 'name': 'Update Cheque',
            'res_model': 'employee.clearance',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_employee_id': self.employee_id.id,
                'default_emp_resignation_id': self.id,
                'default_last_working_date': self.expected_revealing_date,
                'default_date_of_resignation': self.resign_confirm_date,
            }
        }

    def emp_clearance_button(self):
        "Employee Clearance Smart Button"
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Employee Clearance',
            'view_mode': 'tree,form',
            'res_model': 'employee.clearance',
            'domain': [('emp_resignation_id', '=', self.id)],
            'res_id': self.id,
            'context': "{'create': False}"
        }


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    resign_date = fields.Date('Resign Date', readonly=True, help="Date of the resignation")
    resigned = fields.Boolean(string="Resigned", default=False, store=True,
                              help="If checked then employee has resigned")
    fired = fields.Boolean(string="Fired", default=False, store=True, help="If checked then employee has fired")


class ReasonType(models.Model):
    _name = 'reason.type'
    _inherit = ['mail.thread']

    name = fields.Char(string="Name", required=True)
    remarks = fields.Text(string="Remarks")
