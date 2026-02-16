# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class DebitLines(models.TransientModel):
    """ To display the partner's debit details, this model has to be created."""
    _name = "payment.allocation.wizard.debit.lines"
    _description = 'payment Debit Lines'

    rec_id = fields.Many2one('payment.allocation.wizard')
    invoice_id = fields.Many2one('account.move')
    partner_id = fields.Many2one('res.partner', string="Partner")
    name = fields.Char(string="Invoices")
    move_line_id = fields.Many2one('account.move.line', string="Move Line")
    inv_date = fields.Date("Invoice Date")
    date_due = fields.Date("Due Date")
    inv_amount = fields.Float('Invoice Amount')
    inv_unallocated_amount = fields.Float('Unallocated Amount')
    inv_allocate_amount = fields.Float('Allocate Amount')
    is_invoice_allocate = fields.Boolean(string="Allocate")
    balance_amount = fields.Float('Balance')
    alrdy_allocated = fields.Float('Already Allocated Amount')

    @api.onchange('is_invoice_allocate')
    def onchange_is_invoice_allocate(self):
        """ onchange is_invoice_allocate """
        total_payment = []
        for vals in self.rec_id.payment_allocation_ids:
            total_payment.append(vals.amount)
        payment_amount = sum(total_payment)
        if self.is_invoice_allocate:
            for rec in self:
                if rec.inv_unallocated_amount >= payment_amount:
                    rec.inv_allocate_amount = payment_amount
                    payment_amount += rec.inv_unallocated_amount - payment_amount
                else:
                    rec.inv_allocate_amount = rec.inv_unallocated_amount
        else:
            self.inv_allocate_amount = 0.0


class CreditLines(models.TransientModel):
    """ To display the partner's credit details, this model has to be created."""
    _name = "payment.allocation.wizard.credit.lines"
    _description = 'Payment Credit Lines'

    rec_id = fields.Many2one('payment.allocation.wizard')
    name = fields.Char(string="Payment")
    move_line_id = fields.Many2one('account.move.line', string="Move Line")
    date = fields.Date("Payment Date")
    amount = fields.Float('Payment Amount')
    memo = fields.Char('Memo')
