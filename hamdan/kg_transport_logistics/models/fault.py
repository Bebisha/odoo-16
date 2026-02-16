# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date, datetime


class Fault(models.Model):
    _name = 'fault.fault'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Fault'
    _order = "fault_seq desc"
    _rec_name = 'fault_seq'

    partner_id = fields.Many2one('res.partner', string='Driver', help="Name of the Driver",
                                 domain=[('is_driver', '=', True)], required=True)
    driver_id = fields.Many2one('res.partner', string='Driver', help="Name of the Driver", required=False,
                                domain=[('is_driver', '=', True)])

    def _get_customer_domain(self):
        users = self.env.ref('purchase.group_purchase_user').users
        user_ids = []
        for usr in users:
            if usr not in self.env.ref('purchase.group_purchase_manager').users:
                user_ids.append(usr.partner_id.id)
        return [('id', 'in', user_ids)]

    customer_id = fields.Many2one('res.partner', string='Customer', help="Name of the Driver", required=False,
                                  domain=_get_customer_domain)
    email = fields.Char(string="Email", help="Email of the Driver", related='partner_id.email', readonly=False)
    driver_phone = fields.Char('Driver Phone')
    phone = fields.Char(string="Phone", help="Phone of the Driver", related='partner_id.phone', readonly=False)
    street = fields.Char(string="Address", help="Address of the Driver", related='partner_id.street', readonly=False)
    fault_seq = fields.Char(string='Name', copy=False, readonly=False, index=True, default=lambda self: _('New'))
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle', help='Info of the Vehicle')
    vehicle_no = fields.Char(string="Vehicle Reg No", help='Number of the vehicle', related='vehicle_id.license_plate')
    symptoms_note = fields.Html(string='Symptoms', help='Symptoms Related to Fault')
    job_card = fields.Many2one('job.card', string='Job Card NO', help='Job Card of the Number', readonly=False)
    branch_id = fields.Many2one('res.branch', string='Branch', required=True)
    activity = fields.Text(string='Description', help='Details About the Fault')
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    odometer_reading = fields.Float(string='Odometer Reading', help='Shows the reading in odometer of a vehicle',
                                    required=True)
    location_id = fields.Many2one('res.country.state', string='Location')
    fault_location = fields.Many2one('res.country.state', string='Fault Location')
    fault_location_id = fields.Many2one('journey.location', string='Location')
    repairer_id = fields.Many2one('res.users', string="Repairer ")
    supervisor_id = fields.Many2one('res.users', string="Supervisor")
    doc_no = fields.Char(string='Document No', help='No of the Document')
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Low'),
        ('2', 'High'),
        ('3', 'Very High')], string="Priority", default='1', help="Priority for the enquiry")

    state = fields.Selection(
        selection=[
            ('draft', "Draft"),
            ('in_progress', "In Progress"),
            ('done', 'Done'),
            ('release', 'Release'),
            ('cancel', "Cancelled"),
        ],
        string="State", help='Status of the Fault',
        readonly=True, copy=False, index=True,
        tracking=3,
        default='draft')
    create_job = fields.Boolean(string='Job Card', default=False)
    date = fields.Datetime(string='Date', default=lambda self: datetime.now())
    receive_date = fields.Datetime(string="Received Date")
    remarks = fields.Text(string="Remarks")
    completion_date = fields.Datetime(string="Completion Date")
    type = fields.Selection(
        selection=[
            ('internal', 'Internal'),
            ('external', 'External'),
            # ('inspection', 'Inspection')
        ],
        string="Type", required="True", default='internal')
    symptoms_note_ids = fields.One2many('symptoms.note.line', 'fault_id', string="Symptoms Notes")

    @api.onchange('customer_id')
    def onchange_customer_id(self):
        if self.customer_id:
            self.phone = self.customer_id.phone
            self.email = self.customer_id.email
    @api.onchange('partner_id')
    def onchange_driver_id(self):
        if self.partner_id:
            self.driver_phone = self.partner_id.phone
            # self.email = self.customer_id.email

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('vehicle_id'):
                state = self.env['fleet.vehicle.state'].search([('is_vor', '=', True)])
                vehicle = self.env['fleet.vehicle'].search([('id', '=', vals['vehicle_id'])])
                vehicle.state_id = state
            if vals.get('fault_seq', 'New') == 'New':
                vals['fault_seq'] = self.env['ir.sequence'].next_by_code(
                    'fault.sequence') or 'New'
        return super(Fault, self).create(vals_list)

    def action_done(self):
        """ Button action for Done Button"""
        self.state = 'done'
        state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
        if self.job_card.state not in ['done', 'cancel']:
            raise ValidationError(_("Need to confirm the Job card first"))
        self.vehicle_id.state_id = state

    def action_confirm(self):
        """ Button action for Confirm Button"""
        self.state = 'in_progress'

    def action_cancel(self):
        """ Button Action for Cancel Button"""
        self.state = 'cancel'

    def action_reset(self):
        """ Button Action for Reset to Draft Button"""
        self.state = 'draft'

    def action_job(self):
        """ Button action for Create Job Card """
        for rec in self:
            job = self.env['job.card'].create({
                'vehicle_id': rec.vehicle_id.id,
                'vehicle_no': rec.vehicle_no,
                'partner_id': rec.partner_id.id,
                'fault_report': rec.id,
                'branch_id': rec.branch_id.id,
                'type': rec.type,
                'is_job_card': True,
                'symptoms_note_ids': [
                    (0, 0, {
                        'issue_faced': val.issue_faced,
                        'status': val.status
                    })
                    for val in rec.symptoms_note_ids]})
            rec.create_job = True
            rec.job_card = job.id
            return {
                'type': 'ir.actions.act_window',
                'name': 'Job Card',
                'view_mode': 'form',
                'res_model': 'job.card',
                'res_id': job.id
            }

    def action_job_card(self):
        """ Redirect action for Create Job Card """
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Job Card',
            'view_mode': 'form',
            'res_model': 'job.card',
            'res_id': self.job_card.id,

        }

    def action_show_fault_report(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fault Report',
            'view_mode': 'tree,form',
            'res_model': 'fault.fault',
            'domain': [('vehicle_id', '=', self.vehicle_id.id), ('state', 'in', ['draft', 'in_progress'])],
            'context': "{'create': False}"
        }


class SymptomNoteLine(models.Model):
    _name = 'symptoms.note.line'
    _description = 'Symptom Note Line'

    issue_faced = fields.Char(string="Issues Faced")
    fault_id = fields.Many2one('fault.fault', string='Fault')
    status = fields.Selection(
        selection=[
            ('draft', "To Start"),
            ('ongoing', 'Ongoing'),
            ('done', 'Done'),
            ('pending', "Pending"),
            ('cancel', "Cancelled"),
        ],
        string="Status", help='Status of the Symptoms', )
    job_card_id = fields.Many2one('job.card', string='Job Card')
