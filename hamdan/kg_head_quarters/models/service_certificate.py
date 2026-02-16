# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError
from dateutil import relativedelta
# from dateutil.relativedelta import relativedelta
from datetime import datetime


class EmployeeServiceCertificate(models.Model):
    _name = 'service.certificate'
    _description = 'Employee Service Certificate'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='New', string='Code', copy=False, help="Code")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    date = fields.Date(string="Application Date", default=fields.Date.today())
    company_id = fields.Many2one('res.company', string='Company',
                                 related='employee_id.company_id',
                                 help="Company")
    total_yrs_work = fields.Integer(string='Total Years ', compute='_compute_years')
    last_wrking_date = fields.Date(required=True, string='Last Working Day', compute='_compute_last_working_date')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('cancel', 'Cancelled'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('service.certificate.seq')
        return super(EmployeeServiceCertificate, self).create(vals_list)

    def request_certi(self):
        """ action for state of Promotion"""
        if self.is_done == False:
            raise UserError(_("Please get the Request Approved before Confirmation"))
        self.state = 'approved'

    def cancel_certi(self):
        """ action for state of cancel of Promotion"""
        self.state = 'cancel'

    @api.depends('joining_date', 'last_wrking_date')
    def _compute_years(self):
        self.total_yrs_work = False
        for rec in self:
            if rec.joining_date:
                today = fields.Date.today()
                year = relativedelta.relativedelta(rec.last_wrking_date, rec.joining_date)
                years = year.years
                rec.total_yrs_work = years

    @api.depends('employee_id', 'company_id')
    def _compute_last_working_date(self):
        for rec in self:
            if rec.employee_id:
                last_working_date = self.env['hr.gratuity'].sudo().search(
                    [('employee_id', '=', rec.employee_id.id),
                     ('company_id', '=', rec.company_id.id),
                     ('state', '=', 'approve')],
                    order='grat_date desc',  # Get the latest record
                    limit=1
                )
                print(last_working_date,"last_working_date")
                rec.last_wrking_date = last_working_date.grat_date if last_working_date else False
            else:
                rec.last_wrking_date = False