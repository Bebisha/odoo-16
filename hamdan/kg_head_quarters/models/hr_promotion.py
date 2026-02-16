# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
from datetime import date, datetime


class HrPromotion(models.Model):
    _name = 'hr.promotion'
    _description = 'Hr Promotion'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='New', string='Code', copy=False, help="Code")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    work_phone = fields.Char(string='Phone', related='employee_id.work_phone')
    work_email = fields.Char(string='Mail', related='employee_id.work_email')
    date = fields.Date(string="Application Date", default=fields.Date.today())
    address_id = fields.Many2one('res.partner', string='Address', related='employee_id.address_id')
    location_id = fields.Many2one('hr.work.location', string='Work Location', related='employee_id.work_location_id')
    new_designation_id = fields.Many2one('hr.job', string='Promoted Designation', required=True)
    employee_skill_ids = fields.One2many('hr.employee.skill', 'employee_id',
                                         string='Employee Skill', related='employee_id.employee_skill_ids')
    # employee_skill_ids = fields.One2many('hr.employee.skill', 'employee_id',
    #                                      string='Employee Skill')
    notes = fields.Html(string="Description")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Validate'), ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    effective_date = fields.Date(string="Effective Date", copy=False, required=True)

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = "Promotion: " + self.env['hr.employee'].browse(
                vals['employee_id']).name
        return super(HrPromotion, self).create(vals_list)

    def request_promotion(self):
        """ action for state of Promotion"""
        if self.effective_date <= fields.Date.today():
            if self.is_done == False:
                raise UserError(_("Please get the Request Approved before Confirmation"))
            self.employee_id.write({
                'job_id': self.new_designation_id.id,
            })
            self.state = 'approved'
        else:
            self.state = 'pending'

    def cancel_promotion(self):
        """ action for state of cancel of Promotion"""
        self.state = 'cancel'

    def request(self):
        res = super(HrPromotion, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def approve(self):
        res = super(HrPromotion, self).approve()
        for rec in self:
            if rec.is_req_for_approval:
                raise ValidationError(_("Please submit a request for approval before proceeding with approval."))
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.request_promotion()
        return res

    def reset_to_draft_pr(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True

    def reject(self):
        res = super(HrPromotion, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res

    def _cron_check_employee_promotion(self):
        today_promotion_employees = self.search([('state', '=', 'pending'), ('effective_date', '<=', date.today())])
        for emp in today_promotion_employees:
            emp.request_promotion()

    @api.onchange('employee_designation_id', 'new_designation_id')
    def onchange_employee_designation(self):
        for rec in self:
            if rec.employee_designation_id and rec.new_designation_id and rec.employee_designation_id == rec.new_designation_id:
                raise ValidationError(_(
                    "The employee '%s' has the current position as '%s', and the promoted designation cannot be the same. Please select a different designation."
                ) % (rec.employee_id.name, rec.employee_designation_id.name))

