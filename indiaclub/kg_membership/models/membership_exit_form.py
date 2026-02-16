from odoo import _, api, fields, models
from datetime import datetime


class MembershipExit(models.Model):
    _name = 'member.exit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'partner_id'

    member_id = fields.Many2one('member.registration',string='Name')
    partner_id = fields.Many2one('res.partner',string='Member',required=True)
    address = fields.Char(string='Address')
    date_joining = fields.Date(string='Date of Joining')
    tel_no = fields.Char('Tel.No')
    email = fields.Char('Email Id')
    privilege_years = fields.Char(string='Enjoyed Privileges as a member in years')
    reason_leaving = fields.Selection([
        ('club','Do not use club facility'),
        ('time','Lack of Time'),
        ('migration','Migration'),
        ('payment','Break in Payment'),
        ('shift','Shifted Residence away from the club'),
        ('others','Any other reason')],
        string='Reason for Leaving'
    )
    specify = fields.Char(string='Specify the reason')
    street = fields.Char()
    street2 = fields.Char()
    zip = fields.Char()
    city = fields.Char()
    state_id = fields.Many2one('res.country.state', 'Fed. State', domain="[('country_id', '=?', country_id)]")
    country_id = fields.Many2one('res.country')

    @api.onchange('partner_id')
    def onchange_membername(self):
        for rec in self:
            rec.street=rec.partner_id.street
            rec.street2=rec.partner_id.street2
            rec.zip=rec.partner_id.zip
            rec.state_id=rec.partner_id.state_id
            rec.country_id=rec.partner_id.country_id
            rec.tel_no=rec.partner_id.office_phone
            rec.email = rec.partner_id.email
            rec.date_joining = rec.partner_id.date_join
