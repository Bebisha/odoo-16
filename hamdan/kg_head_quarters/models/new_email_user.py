# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class NewEmailUser(models.Model):
    _name = 'hr.email.user'
    _description = 'New Email User Request'
    _rec_name = 'employee_id'
    _inherit = ['approval.mixin', 'mail.thread']

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    company_id = fields.Many2one('res.company', string='Company', related='employee_id.company_id')
    address_id = fields.Many2one('res.partner', string='Address', related='employee_id.address_home_id')
    date = fields.Date(string='Application Date', default=fields.Date.today(), help="Date")
    personal_email = fields.Char(string='Personal Email')
    work_email = fields.Char(string='Work Email', required=True)
    work_mail_domain = fields.Char(default='HAMDANOMAN.COM', readonly=True)
    product_id = fields.Many2one('product.product', string='Product')
    authorization_id = fields.Many2one('authorize.access', string='Authorization')
    file_name = fields.Char(string='File Name')
    biometrics = fields.Boolean(string="Biometrics", default=False)
    mobile = fields.Boolean(string="Mobile", default=False)
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')
    it_user = fields.Many2one("res.users", store=True, compute='get_users')
    state = fields.Selection([
        ('incomplete', 'Incomplete'),
        ('complete', 'Complete'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='incomplete', string='Status', tracking=True, copy=False, readonly=False)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    permission = fields.Selection(
        [('full_control', 'Full Control'), ('modify', 'Modify'), ('read', 'Read'), ('write', 'Write')],string="Permission")
    note = fields.Text(string="Note")
    software_ids = fields.One2many('email.user.software', 'emai_user_id', string="Software")

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            rec.it_user = int(get_param('kg_head_quarters.it_user'))

    def request_email(self):
        """ action for state of employee duty joining"""
        if self.is_done == False:
            raise UserError(_("Please get the Request Approved before Confirmation"))
        email = self.work_email + '@' + self.work_mail_domain
        self.employee_id.write({
            'work_email': email,
        })
        self.state = 'complete'

    def cancel_email(self):
        """ action for state of cancel of employee duty joining"""
        self.state = 'cancel'


class Authorization(models.Model):
    _name = 'authorize.access'
    _description = 'Authorization'

    name = fields.Char(string='Access')


class EmailUserSoftwares(models.Model):
    _name = 'email.user.software'
    _description = 'New Email User Software'

    name = fields.Char(string="software")
    emai_user_id = fields.Many2one('hr.email.user')
