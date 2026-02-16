# -*- coding: utf-8 -*-
from email.policy import default

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class AppointeeDutyJoining(models.Model):
    _name = 'appointee.duty.joining'
    _description = 'Appointee Duty Joining'
    # _rec_name = 'employee_id'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default="New", copy=False)
    employee_id = fields.Many2one('hr.employee', string='Employee')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    company_id = fields.Many2one('res.company', string='Company', related='employee_id.company_id')
    date = fields.Date(string='Application Date', default=fields.Date.today(), help="Date")
    address_id = fields.Many2one('res.partner', string='Address', related='employee_id.address_home_id')
    country_id = fields.Many2one('res.country', string='Nationality', related='employee_id.country_id')
    passport_no = fields.Char(string='Passport No', related='employee_id.passport_id')
    passport_expiry_date = fields.Date(string='Passport Expiry date', related='employee_id.passport_expiry_date')
    visa_expiry_date = fields.Date(string='Visa Expiry Date', related='employee_id.visa_expire')
    division_user = fields.Many2one("res.users", store=True, compute='get_users')
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')
    person_user = fields.Many2one("res.users", store=True, compute='get_users')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            if rec.employee_manager_id:
                rec.person_user = rec.employee_manager_id.user_id
            # rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            # rec.person_user = int(get_param('kg_head_quarters.division_user'))
            if rec.employee_designation_id.is_hr:
                hr = self.env['hr.employee'].search([('job_id', '=', rec.employee_designation_id.id)], limit=1)
                rec.hr_user = hr.user_id.id
            if rec.company_id:
                gm = self.env.ref('kg_base.hamdan_group_gm')
                count = 0
                for user in gm.users:
                    if user.company_id.id == self.company_id.id and user.state == 'active':
                        count += 1
                        if count == 1:
                            rec.division_user = user.id

    def request_appointee_duty_joining(self):
        """ action for state of appointee duty joining"""
        if self.is_done == False:
            raise UserError(_("Please get the Request Approved before Confirmation"))
        self.state = 'approved'

    def cancel_appointee_duty_joining(self):
        """ action for state of cancel of appointee duty joining"""
        self.state = 'cancel'
        
    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('appointee.duty.joining.seq')
        return super(AppointeeDutyJoining, self).create(vals_list)
