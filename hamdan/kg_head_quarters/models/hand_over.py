# -*- coding: utf-8 -*-


from odoo import models, fields, api, _, tools
from odoo.exceptions import AccessDenied, UserError


class HandOver(models.Model):
    _name = 'hand.over'
    _description = "Hand Over"
    _rec_name = 'name'
    _inherit = ['mail.thread']

    name = fields.Char("Name", copy=False, readonly=True, index=True, default='New')
    type = fields.Selection([("hand_over", "Hand Over"), ("take_over", "Take Over")], string="Type")
    state = fields.Selection(
        [("draft", "Draft"), ("done", "Done"), ("cancel", "Cancel")],
        string="Status",
        default="draft",
        readonly=True,
        tracking=True,
    )

    active = fields.Boolean("Active", default=True,tracking=True)
    user_id = fields.Many2one('res.users',string="Responsible", required=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id, required=True)

    by_partner = fields.Many2one('res.partner', string="By")
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
    location = fields.Char(string="Location", required=True)
    work_location_id = fields.Many2one('hr.work.location', 'Work Location', required=True)
    designation = fields.Many2one('hr.job', string='Designation', related='employee_id.job_id')
    reporting_authority = fields.Char(string="Reporting Authority", required=True)
    reporting_authority_id = fields.Char(string="Reporting Authority's ID", required=True)
    reporting_authority_designation = fields.Char(string="Reporting Authority's Designation", required=True)
    date = fields.Datetime("Request Date", default=fields.Date.context_today,
                           help="Date for the Hand Over to happen")
    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        string="Attachments",
    )

    takeover_by_partner = fields.Many2one('res.partner', string="By")
    takeover_employee_id = fields.Many2one('hr.employee', string="Employee ID")
    takeover_location = fields.Char(string="Location")
    takeover_work_location_id = fields.Many2one('hr.work.location', 'Work Location')
    takeover_designation = fields.Many2one('hr.job', string='Designation', related='takeover_employee_id.job_id')
    takeover_reporting_authority = fields.Char(string="Reporting Authority")
    takeover_reporting_authority_id = fields.Char(string="Reporting Authority's ID")
    takeover_reporting_authority_designation = fields.Char(string="Reporting Authority's Designation")

    notes = fields.Char("Remarks")
    outstanding_issues = fields.Text(string="Outstanding Issues")
    imp_business_contact = fields.Text(string="Business contact")
    imp_documents = fields.Text(string="Document")
    immediate_actionable_if_any = fields.Text(string="Immediate Actionable")

    @api.onchange('employee_id')
    def onchange_employee_id(self):
        self.work_location_id = self.employee_id.work_location_id.id
        self.user_id = self.employee_id.parent_id.id

    @api.model_create_multi
    def create(self, values):
        for value in values:
            if 'type' in value:
                if value.get('type') == 'hand_over':
                    value['name'] = self.env['ir.sequence'].get('hand.over.seq') or 'New'
                else:
                    value['name'] = self.env['ir.sequence'].get('take.over.seq') or 'New'
        return super(HandOver, self).create(values)

    def request_handover_action(self):
        """ Action for Request Handover"""
        self.state = 'done'
