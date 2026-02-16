from datetime import date, datetime
import re


from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class GuestRegistration(models.Model):
    _name = 'guest.registration'
    _description = 'Guest Registration'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    # submit_date = fields.Date(string='Submit Date')
    registration_date = fields.Datetime(string='Registration Date')
    # registration_time = fields.Char(string='Registration Time')
    guest_name = fields.Char(string='Guest Name')
    entry_reason = fields.Selection([
        ('event', 'Event'),
        ('party', 'Party'),
        ('sports', 'Sports'),
        ('normal', 'Normal'),
        ('mnc', 'MNC'),
        ('visitor', 'Visitor'),
    ], string="Entry Reason", tracking=True,required=True)
    entry_reason_id= fields.Many2one('event.event',string='Event')
    entry_party_id= fields.Many2one('event.event',string='Party')
    sports_id = fields.Many2one('sports.activity',string='Sports')
    sports_ids = fields.Many2many('sports.activity',string='Sports')
    meeting_person = fields.Char(string='Whom to meet')
    meeting_name = fields.Char(string='Meeting Name')
    visitor_company = fields.Char(string='Visitor Company')
    id_card = fields.Binary(string='ID Card')
    guest_id_proof = fields.Char(string='Contact No/Emirates Id(Guest)')


    # attachment = fields.Many2many('ir.attachment', 'attach_rel', 'doc_id', 'attach_id3',
    #                               string="Attachment",
    #                               help='You can attach the copy of your document', copy=False)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.user.company_id.id, index=1)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
    ], string="States", tracking=True, default='draft')
    guest_id = fields.Many2one('res.partner')
    guest_type = fields.Selection([('guest', 'Guest'),
                                   ('contractor', 'Contractor')], string='Guest Type', default='guest')
    is_guest = fields.Boolean(string='Guest', default=False)
    member_id = fields.Many2one('res.partner', 'Member')
    guest_line_ids = fields.One2many('kg.guest.details','guest_reg_id')
    guest_count = fields.Integer(compute='_compute_guest_count')
    membership_no = fields.Char(string="Membership No")

    @api.depends('guest_line_ids')
    def _compute_guest_count(self):
        for rec in self:
            rec.guest_count=len(rec.guest_line_ids)

    @api.onchange('registration_date')
    def onchange_registration_date(self):
        if self.registration_date:
            if self.registration_date.date() < date.today():
                raise ValidationError(_('Registration Date cannot be in the past'))

    # @api.model
    # def get_member_guest(self, num):
    #     if num:
    #         member_id = self.env['res.partner'].sudo().search([('membership_no', '=', num)])
    #         if member_id:
    #             return {'member': member_id.id,
    #                     'member_name': member_id.name,
    #                     }




    # def _compute_entry_reason(self):
    #     for record in self:
    #         if record.entry_reason_id:
    #             record.entry_reason = record.entry_reason_id.name
    #         else:
    #             record.entry_reason = ''

    # entry_reason_hide = fields.Boolean(string='Hide Entry Reason', compute='_compute_entry_reason_hide')

    # @api.onchange('entry_reason')
    # def _onchange_entry_reason(self):
    #     if self.entry_reason == 'event':
    #         self.sports_id = False
    #     elif self.entry_reason == 'sports':
    #         self.entry_reason_id = False
    #
    # @api.depends('entry_reason_id')
    # def _compute_entry_reason_hide(self):
    #     for record in self:
    #         if record.entry_reason == 'sports':
    #             record.entry_reason_hide = True
    #         else:
    #             record.entry_reason_hide = False

    def action_approve(self):
        for rec in self:
            if rec.guest_line_ids:
                # Assuming guest_line_ids is a one2many field
                guest_names = rec.guest_line_ids.mapped('guest_name')
                if guest_names:
                    partner = self.env['res.partner'].create({
                        'name': guest_names[0],  # Use the first guest name, modify as needed
                        'is_guest': True,
                        'date_join': rec.registration_date,
                        'guest_type': rec.guest_type,
                    })
                    rec.write({'state': 'approve', 'guest_id': partner.id})



    def action_reject(self):
        self.write({'state': 'reject'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('guests.registration') or _('New')
        request = super(GuestRegistration, self).create(vals)
        return request

    @api.model
    def get_last_ref_number(self):
        guest_id = self.env['guest.registration'].sudo().search([], order='name desc', limit=1)
        last_ref_number = guest_id.name
        if last_ref_number:
            match = re.search(r'(\D*)(\d+)', last_ref_number)
            if match:
                prefix = match.group(1)
                numeric_part = match.group(2)
                numeric_value = int(numeric_part)
                next_numeric_value = numeric_value + 1

                guest_sequence = self.env['ir.sequence'].sudo().search(
                    [('code', '=', 'guests.registration')], limit=1)
                padding = guest_sequence.padding
                next_ref_number = f"{prefix}{next_numeric_value:0{padding}d}"
        else:
            default_starting_value = 1  # You can adjust this based on your requirement
            guest_sequence = self.env['ir.sequence'].sudo().search(
                [('code', '=', 'guests.registration')], limit=1)
            padding = guest_sequence.padding
            prefix= guest_sequence.prefix
            next_ref_number = f"{prefix}{default_starting_value:0{padding}d}"


        return {'lastRefNumber': next_ref_number}

class GuestRegistrationDetails(models.Model):
    _name = 'kg.guest.details'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    guest_name = fields.Char(string='Name',required=True)
    id_proof = fields.Binary(string='ID Proof', required=True)
    guest_id_proof = fields.Char(string='Contact No/Emirates Id')
    guest_reg_id = fields.Many2one('guest.registration')
    sports_ids = fields.Many2many('sports.activity',string='Sports')

