from odoo import _, api, fields, models
from datetime import datetime


class DuplicateCard(models.Model):
    _name = 'member.duplicate.card'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    partner_id = fields.Many2one('res.partner',required=True,string='Member')
    name = fields.Char(string='Member Name')
    membership_id =fields.Many2one('member.registration',string='Member')
    membership_no = fields.Char(string='Membership No')
    office_phone = fields.Char(string='Office Phone')
    dob = fields.Date(string='Date of Birth')
    nationality = fields.Many2one('res.country', string='Nationality')
    issuance_date = fields.Date(string='Issuance Date')
    card_type = fields.Selection([
        ('duplicate', 'Duplicate'),
        ('lost', 'Lost'),
        ('new', 'New'), ], string='Card Type')
    reason = fields.Text(string='Reason')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
    ], string="States", required=True, tracking=True, default='draft')

    @api.onchange('partner_id')
    def onchange_member(self):
        self.membership_no=self.partner_id.membership_no
        self.dob = self.partner_id.dob
        self.nationality = self.partner_id.member_nationality
        self.office_phone = self.partner_id.office_phone


    def action_submit(self):
        # record = self.env['res.partner'].create({
        #     'name': self.name,
        #     'free_member': True,
        #     'membership_no': self.membership_no,
        #     'phone': self.office_phone,
        #
        # })
        # return self.write({'state': 'approve','partner_id':record.id})
        return self.write({'state':'approve'})

    def action_cancel(self):
        return self.write({'state':'cancel'})


