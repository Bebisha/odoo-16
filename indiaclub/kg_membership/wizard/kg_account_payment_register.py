# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PaymentRegister(models.TransientModel):
    _name = 'payment.register'
    _description = 'Register Payment'


    partner_id = fields.Many2one('res.partner')
    amount =fields.Float(string='Amount')
    journal_id = fields.Many2one(
        comodel_name='account.journal',domain="[('type', 'in', ('bank', 'cash'))]"
        )
    payment_date = fields.Date(string="Payment Date", required=True,
                               default=fields.Date.context_today)
    # account_id = fields.Many2one('account.account',string='account')
    cancel_id = fields.Many2one('membership.cancellation')
    member_id = fields.Many2one('res.partner')
    state = fields.Selection([
        ('paid', 'Paid')],string='State')


    def action_create_payment(self):
        payment = self.env['account.payment'].create({
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'partner_id': self.partner_id.id,
            'payment_type': 'outbound',

        })
        payment.action_post()
        mem_cancel= self.env['membership.cancellation'].search([('id','=',self.cancel_id.id)])
        mem_cancel.write({'state': 'paid'})
        # if mem_cancel.state == 'paid':
        #     sale_sub = self.env['sale.order'].search([('partner_id','=',self.partner_id.id)])
        #     for rec in sale_sub:
        #         rec.action_cancel()
        #         dependent = self.partner_id.child_ids
        #
        #         user = self.env['res.users'].search([('partner_id', '=', self.partner_id.id), ('active', '=', True)], limit=1)
        #         if user:
        #             user.active = False
        #         self.partner_id.write({'active': False,'status':'cancel'})
        #
        #         for dependents in dependent:
        #             dependents.write({'active':False,'status':'cancel'})






        # for data in self:
        #     invoice = self.env['account.move']
        #     journal = self.journal_id
        #     lines = []
        #     # for rec in data.line_ids:
        #     vals = {'account_id': data.partner_id.member_id.property_account_receivable_id.id,
        #             'partner_id': data.partner_id.member_id.id or False,
        #             'credit': data.amount,
        #             'debit': 0.00}
        #
        #     lines.append((0, 0, vals))
        #
        #     lines.append((0, 0, {'account_id': data.account_id.id,
        #                          'partner_id': False,
        #                          'credit': 0.00,
        #                          'debit': data.amount}))
        #
        #     vals = {'partner_id': data.partner_id.id,
        #             'journal_id': journal.id,
        #             'date': data.payment_date,
        #             'line_ids':lines,
        #             'cancel_id':data.cancel_id.id
        #
        #             }
        #     rec = invoice.create(vals)
        #     rec.action_post()
            # return data.write({'state': 'paid'})

