# -*- coding: utf-8 -*-
from email.policy import default

from odoo import fields, models, _, api
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class PassportWithdrawal(models.Model):
    _name = 'hr.passport.withdrawal'
    _description = 'Passport Withdrawal'
    _inherit = ['approval.mixin', 'mail.thread']
    # _rec_name = 'employee_id'

    name = fields.Char(default='New', copy=False)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    address_id = fields.Many2one('res.partner', string='Address', related='employee_id.address_home_id')
    country_id = fields.Many2one('res.country', string='Nationality', related='employee_id.country_id')
    passport_no = fields.Char(string='Passport No', related='employee_id.passport_id')
    date = fields.Date(string='Application Date', default=fields.Date.today(), help="Date")
    passport_expiry_date = fields.Date(string='Passport Expiry date', related='employee_id.passport_expiry_date')
    visa_expiry_date = fields.Date(string='Visa Expiry Date', related='employee_id.visa_expire')
    passport_type = fields.Char(string="Passport Type")
    resubmit_date = fields.Date(string="Resubmit Date", required=True)
    reason = fields.Html(string="Reason for WithDrawal")
    approved_officer = fields.Many2one('res.users', string="Responsible Officer")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
        ('return', 'Returned'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    reason_for_withdrawal = fields.Many2one('reason.withdrawal', string="Reason For Withdrawal", required=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    
    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.passport.withdrawal.seq')
        return super(PassportWithdrawal, self).create(vals_list)

    def request_withdrawal(self):
        """ Action for Requesting Withdrawal"""
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("Please get the Request Approved before Confirmation"))
            rec.state = 'validate'

    def cancel_withdrawal(self):
        """ Action for cancelling Withdrawal"""
        for rec in self:
            rec.state = 'cancel'

    def return_withdrawal(self):
        """ Action for returning the Withdrawal Request """
        for rec in self:
            rec.state = 'return'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'


class ReasonPPwithdrawal(models.Model):
    _name = 'reason.withdrawal'
    _description = 'Reason Withdrawal'

    name = fields.Char(string='Reasons')
