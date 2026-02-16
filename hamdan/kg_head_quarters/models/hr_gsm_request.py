from email.policy import default

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class GSMRequest(models.Model):
    _name = 'hr.gsm.request'
    _description = 'GSM Request'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string='Name',default='New', copy=False, help="Code")
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                  default=lambda self: self.env.user.employee_id.id, )
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    requesting_date = fields.Date(string="Request Date", default=fields.Date.today())
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    notes = fields.Html(string="Description")
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')
    division_user = fields.Many2one("res.users", store=True, compute='get_users')
    ceo_user = fields.Many2one("res.users", store=True, compute='get_users')
    sim_card_package = fields.Selection(
        [('blue', 'Blue'), ('green', 'Green'), ('orange', 'Orange'), ('silver', 'Silver'), ('gold', 'Gold')],
        string='SIM Card Package', groups='hr.group_hr_manager')
    request_type = fields.Selection([('new', 'New Request'), ('upgrade', 'Upgrade')], string='Request Type')
    mobile_number = fields.Char(string="Mobile Number")
    annual_plan = fields.Char(string="Annual Plan")
    pin_1 = fields.Char(string="PIN 1")
    pin_2 = fields.Char(string="PIN 2")
    puk_1 = fields.Char(string="PUK 1")
    puk_2 = fields.Char(string="PUK 2")
    monthly_limit = fields.Float(string='Monthly Limit')
    id_of_employee = fields.Char(string='Employee ID')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('validate', 'Approved Department'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.gsm')
        return super(GSMRequest, self).create(vals_list)

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            if rec.employee_manager_id:
                rec.division_user = rec.employee_manager_id and rec.employee_manager_id.user_id and rec.employee_manager_id.user_id.id or False
            rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            rec.ceo_user = int(get_param('kg_head_quarters.ceo_user'))

    def request_gsm(self):
        """ Action for Requesting GSM"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.state = 'validate'

    def cancel_gsm(self):
        """ Action for cancelling GSM"""
        for rec in self:
            rec.state = 'cancel'

    def reject_gsm(self):
        """ Action for rejecting GSM"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
