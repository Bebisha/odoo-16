# -*- coding: utf-8 -*-
from odoo import models, fields, api, _, tools
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class VehicleHandOver(models.Model):
    _name = 'vehicle.hand.over'
    _description = "Vehicle Hand Over"
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)
    name = fields.Char("Name", copy=False, readonly=True, index=True, default='New')
    state = fields.Selection(
        [("draft", "Draft"), ("done", "Done"), ("cancel", "Cancel")],
        string="Status",
        default="draft",
        readonly=True,
        tracking=True,
    )
    active = fields.Boolean("Active", default=True)
    user_id = fields.Many2one('res.users', string="Responsible", required=True)
    date = fields.Datetime("Request Date", default=fields.Date.context_today,
                           help="Date for the Hand Over to happen", required=True)
    vehicle_registration = fields.Char('Registration', required=True)
    fuel_reading = fields.Float('Fuel Reading', required=True)
    odoo_meter_reading = fields.Float('Odometer Reading', required=True)

    releasing_employee_id = fields.Many2one('hr.employee', string="Releasing Employee", required=True)
    releasing_emp_job_id = fields.Many2one('hr.job', string="Position", required=True)
    releasing_emp_barcode = fields.Char(string="Emp. No", help="ID used for employee identification.", copy=False, required=True)
    releasing_emp_signature = fields.Html("Signature")
    receiving_employee_id = fields.Many2one('hr.employee', string="Receiving Employee", required=True)
    receiving_emp_job_id = fields.Many2one('hr.job', string="Position", required=True)
    receiving_emp_signature = fields.Html("Signature")
    receiving_emp_barcode = fields.Char(string="Emp. No", help="ID used for employee identification.", copy=False, required=True)
    notes = fields.Text("Notes")
    attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        string="Attachments",
    )
    damage = fields.Text(string="Damage Key")
    fleet_id = fields.Many2one('fleet.vehicle', string="Vehicle", required=True)

    @api.onchange('releasing_employee_id', 'receiving_employee_id')
    def onchange_employee_id(self):
        if self.releasing_employee_id and self.receiving_employee_id and self.releasing_employee_id == self.receiving_employee_id:
            raise UserError(_("Receiving/Releasing persons should not be the same!"))
        if self.releasing_employee_id:
            self.releasing_emp_job_id = self.releasing_employee_id.job_id.id
            self.releasing_emp_barcode = self.releasing_employee_id.employee_code
        if self.receiving_employee_id:
            self.receiving_emp_job_id = self.receiving_employee_id.job_id.id
            self.receiving_emp_barcode = self.receiving_employee_id.employee_code

    @api.model_create_multi
    def create(self, values):
        for value in values:
            value['name'] = self.env['ir.sequence'].get('vehicle.hand.over.seq') or 'New'
        return super(VehicleHandOver, self).create(values)

    def request_handover(self):
        """ action for state of vehicle hand over"""
        self.state = 'done'
