# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class RenewalPaymentRegister(models.TransientModel):
    _name = 'renewal.payment.register'
    _description = 'Register Payment'


    partner_id = fields.Many2one('res.partner')
    amount =fields.Float(string='Amount')
    journal_id = fields.Many2one(
        comodel_name='account.journal',domain="[('type', 'in', ('bank', 'cash'))]"
        )
    payment_date = fields.Date(string="Payment Date", required=True,
                               default=fields.Date.context_today)
    # account_id = fields.Many2one('account.account',string='account')
    renewal_id = fields.Many2one('membership.renewal')
    member_id = fields.Many2one('res.partner')
    state = fields.Selection([
        ('paid', 'Paid')],string='State')
    currency_id = fields.Many2one('res.currency')
    ref = fields.Char(string='Memo')



    def action_create_payment(self):
        payment = self.env['account.payment'].create({
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'partner_id': self.partner_id.id,
            'ref': self.sale_id.name,
            'sale_id':self.sale_id.id

        })
        payment.action_post()
        self.sale_id.action_confirm()