# -*- coding: utf-8 -*-
from collections import defaultdict
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PaymentRegisterWizard(models.TransientModel):
    _name = 'payment.register.wizard'
    _description = 'Register Payment'

    partner_id = fields.Many2one('res.partner')
    user_id = fields.Many2one('res.users')
    amount = fields.Float(string='Amount')
    journal_id = fields.Many2one(
        comodel_name='account.journal', domain="[('type', 'in', ('bank', 'cash'))]"
    )
    payment_date = fields.Date(string="Payment Date", required=True,
                               default=fields.Date.context_today)
    # account_id = fields.Many2one('account.account',string='account')
    event_id = fields.Many2one('event.event')
    member_id = fields.Many2one('res.partner')
    state = fields.Selection([
        ('paid', 'Paid')], string='State')

    def action_create_payment(self):
        if not self.event_id.partner_id:
            self.event_id.sudo().write({'partner_id': self.partner_id.id})
        elif self.event_id.partner_id != self.partner_id:
            raise UserError("All payments related to this event must have the same partner.")
        payment = self.env['account.payment'].create({
            'amount': self.amount,
            'journal_id': self.journal_id.id,
            'partner_id': self.partner_id.id,
            'date': self.payment_date,
            'payment_type': 'inbound',
            # 'event_id': self.event_id.id,

        })
        payment.action_post()
        # self.event_id.write({'partner_id': self.partner_id.id})
        self.event_id.sudo().payment_ids |= payment

        if self.event_id.invoice_id:
            (payment.line_ids + self.event_id.invoice_id.line_ids).filtered(
                lambda
                    line: line.account_id == payment.destination_account_id and not line.reconciled
            ).reconcile()
        """ Creating invoice for advance payment """

        invoice_line_vals = []
        journal = self.env['account.journal'].sudo().search([('type', 'in', ['bank', 'cash', 'sale'])], limit=1)
        account = self.env['account.account'].sudo().search([('code', '=', 21100055)])
        if not self.event_id.hall_id:
            raise UserError("Please select a hall for the event!")

        if not journal:
            raise UserError(_("No bank or cash journal found. Please configure one."))

        invoice_line_vals.append((0, 0, {
            'name': f"Advance Received for {self.event_id.name}",
            'quantity': 1,
            'price_unit': self.amount,
            'account_id': account.id,
        }))

        invoice_vals = {
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id if self.partner_id else self.event_id.member_id.id,
            'event_id': self.event_id.id,
            'journal_id': journal.id,
            'invoice_date': date.today(),
            'invoice_line_ids': invoice_line_vals,
        }

        invoice = self.env['account.move'].create(invoice_vals)
        invoice.action_post()

        (payment.line_ids + invoice.line_ids).filtered(
            lambda line: line.account_id == payment.destination_account_id and not line.reconciled
        ).reconcile()


