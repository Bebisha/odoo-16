# -*- coding: utf-8 -*-


from odoo import models, fields, api, _, tools
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError

class MobilForm(models.Model):
    _name = 'mobile.form'
    _description = "I.T/Mobile Form"
    _rec_name = 'name'
    _inherit = ['approval.mixin','mail.thread','mail.activity.mixin']

    name = fields.Char("Name", copy=False, readonly=True, index=True, default='New')
    type = fields.Selection([("complete", "Complete"),("incomplete", "Incomplete")], string="Type", default="complete")
    state = fields.Selection(
        [("draft", "Draft"),("done", "Done"), ("cancel", "Cancel")],
        string="Status",
        default="draft",
        readonly=True,
        tracking=True,
    )
    active = fields.Boolean("Active", default=True)
    user_id = fields.Many2one('res.users', string="Responsible")
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)
    date = fields.Datetime("Request Date", default=fields.Date.context_today)
    f_name = fields.Char("First Name", required=True)
    l_name = fields.Char("Last Name")
    department_id = fields.Many2one('hr.department', string="Department", related='employee_id.department_id')
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    emp_barcode = fields.Char(string="Emp. No", help="ID used for employee identification.", copy=False, related='employee_id.identification_id')
    job_id = fields.Many2one(related='employee_id.job_id')
    job_tittle = fields.Char(string="Job Tittle")
    work_location_id = fields.Many2one('hr.work.location', 'Work Location', related='employee_id.work_location_id')
    mobile = fields.Char(unaccent=False, related='employee_id.work_phone')
    office_po_box = fields.Char("Office P.O Box")
    office_pc = fields.Char("Office PC")
    office_phone = fields.Char(unaccent=False)
    email = fields.Char(related='employee_id.work_email')
    email_formatted = fields.Char(
        'Formatted Email', compute='_compute_email_formatted',
        help='Format email address "Name <email@domain>"')
    mobile_type_normal = fields.Boolean( string="Normal", default=False)
    mobile_type_smart_phone = fields.Boolean( string="Smart Phone", default=False)
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    max_cost_normal = fields.Monetary('Normal Mobile Max. Cost', currency_field='currency_id', tracking=True)
    max_cost_smart_phone = fields.Monetary('Smart Phone Max. Cost', currency_field='currency_id', tracking=True)
    mobile_notes = fields.Char("Notes")

    sim_num = fields.Integer(string="GSM No")
    sim_limit = fields.Integer(string="Usage Limit")
    increase_limit = fields.Boolean(string="Increase Limit")
    in_sim_limit_old = fields.Integer(string="Limit Old")
    in_sim_limit_new = fields.Integer(string="Limit New")
    decrease_limit = fields.Boolean(string="Decrease Limit")
    de_sim_limit_old = fields.Integer(string="Limit Old")
    de_sim_limit_new = fields.Integer(string="Limit New")
    sim_notes = fields.Char("Notes")
    notes = fields.Char("Notes")
    gsn_no = fields.Char(related='employee_id.gsn_no',string='GSM No.')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.onchange('employee_id')
    def onchange_employee_id(self):
        self.f_name = self.employee_id.name
        self.sim_num = self.employee_id.gsn_no
        self.sim_limit = self.employee_id.usage_limit

    @api.model_create_multi
    def create(self, values):
        for value in values:
            value['name'] = self.env['ir.sequence'].get('mobile.form.seq') or 'New'
        return super(MobilForm, self).create(values)

    def request_mobile(self):
        """ Request Mobile for each employee"""
        if not self.is_done:
            raise UserError(_("Please get the request Approved before Confirmation"))
        self.state = 'done'

    def cancel_mobile(self):
        self.state = 'cancel'