# -*- coding: utf-8 -*-
from email.policy import default

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class DonationRequest(models.Model):
    _name = 'donation.request'
    _description = 'Donation Request'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='New', string='Name', copy=False,)
    partner_id = fields.Many2one('res.partner', string="Partner", required=True)
    contact_address = fields.Char(string='Address', related='partner_id.street')
    city = fields.Char(string='City', related='partner_id.city')
    zip = fields.Char(string='Zip', related='partner_id.zip')
    mobile = fields.Char(string='Mobile', related='partner_id.mobile')
    email = fields.Char(string="Email", related='partner_id.email')
    company_id = fields.Many2one('res.company', string="Company",
                                 default=lambda self: self.env.user.company_id, readonly=True,
                                 help="Login user Company")
    date = fields.Date(string="Application Date", default=fields.Date.today())
    donation_amount = fields.Monetary(string="Amount", required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    credit_account_id = fields.Many2one('account.account', string="Credit Account")
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    journal_id = fields.Many2one('account.journal', string="Journal")
    move_id = fields.Many2one('account.move', string="Journal Entry", copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('cancel', 'Cancelled'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hamdan.donation.seq')
        return super(DonationRequest, self).create(vals_list)

    def request_donation(self):
        """ Action for Requesting Bonus"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            timenow = fields.date.today()
            amount = rec.donation_amount
            don_name = rec.partner_id.name
            reference = rec.name
            journal_id = rec.journal_id.id
            debit_account_id = rec.debit_account_id.id
            credit_account_id = rec.credit_account_id.id
            debit_vals = {
                'name': don_name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,

            }
            credit_vals = {
                'name': don_name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,

            }
            vals = {
                'name': 'Donation For' + ' ' + don_name,
                'narration': don_name,
                'ref': reference,
                'journal_id': journal_id,
                'date': timenow,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }
            move = self.env['account.move'].create(vals)
            rec.move_id = move.id
            rec.state = 'confirm'

    def cancel_donation(self):
        """ Action for cancelling Bonus"""
        for rec in self:
            rec.state = 'cancel'
