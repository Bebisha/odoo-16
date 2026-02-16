# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class AccountPaymentRegisterInh(models.TransientModel):
    _inherit = 'account.payment.register'

    def action_create_payments(self):
        """ action create payment """
        res = super(AccountPaymentRegisterInh, self).action_create_payments()
        active_ids = self._context.get('active_ids')
        active_model = self._context.get('active_model')
        payments = False
        if 'res_id' in res:
            payments = self.env['account.payment'].browse(res['res_id'])

        if active_ids and active_model == 'account.move':
            invoices = self.env['account.move'].browse(active_ids)
            data = []
            for invoice in invoices:
                payment = self.env['advance.allocations'].search(
                    [('invoice_id', '=', invoice.id), ('type', '=', 'payment'),
                     ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                payment_amount = sum(payment.mapped('amount'))
                unallocated_amount = invoice.amount_residual - payment_amount
                val_2 = 0
                if invoice.move_type == 'out_invoice':
                    if invoice.line_ids.filtered(lambda l: l.credit == 0):
                        val_2 = invoice.line_ids.filtered(lambda l: l.credit == 0)[0].id
                elif invoice.move_type == 'in_invoice':
                    if invoice.line_ids.filtered(lambda l: l.debit == 0):
                        val_2 = invoice.line_ids.filtered(lambda l: l.debit == 0)[0].id
                if unallocated_amount >= self.amount:
                    payments.kg_invoice_ids = [(4, invoice.id)]
                    if invoice.move_type == 'out_invoice':
                        vals = {
                            'name': invoice.name,
                            'invoice_date': invoice.invoice_date,
                            'invoice_date_due': invoice.invoice_date_due,
                            'amount_total_signed': invoice.amount_total_signed,
                            'amount_residual': invoice.amount_residual_signed,
                            'allocated_amount': self.amount,
                            'invoice_line_id': invoice.id,
                            'inv_line_id': val_2,
                        }
                        data.append((0, 0, vals))
                    elif invoice.move_type == 'in_invoice':
                        vals = {
                            'name': invoice.name,
                            'invoice_date': invoice.invoice_date,
                            'invoice_date_due': invoice.invoice_date_due,
                            'amount_total_signed': invoice.amount_total_signed*-1,
                            'amount_residual': invoice.amount_residual_signed*-1,
                            'allocated_amount': self.amount,
                            'invoice_line_id': invoice.id,
                            'inv_line_id': val_2,
                        }
                        data.append((0, 0, vals))
            payments.payment_lines_ids = data
        res['context'] = "{'create': False, 'direct_creation':True}"

        return res
