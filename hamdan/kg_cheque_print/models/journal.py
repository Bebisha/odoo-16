# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    cheque_layout_id = fields.Many2one('kg.cheque.layout', string="Cheque Layout")


class AccountPaymentInherit(models.Model):
    _inherit = 'account.payment'

    def action_print_cheque(self):
        if self.payment_method_line_id.code == 'check_printing':
            if not self.journal_id.cheque_layout_id:
                raise ValidationError(_('Please Configure Cheque Layout in journal !'))
            return self.env.ref('kg_cheque_print.kg_cheque_print_report').report_action(self)
        else:
            raise ValidationError(_('You can print only for check payment method !'))

    def get_reconciled_bills_list(self):
        invoices = self.reconciled_invoice_ids.mapped('name') if self.reconciled_invoice_ids else []
        bills = self.reconciled_bill_ids.mapped('name') if self.reconciled_bill_ids else []
        combined = invoices + bills
        return combined[:5]


    def action_draft(self):
        res = super(AccountPaymentInherit, self).action_draft()
        if self and self.cheque_leaf_no:
           self.cheque_leaf_no.status = 'draft'
        return res

    def action_cancel(self):
        res = super(AccountPaymentInherit, self).action_cancel()
        if self and self.cheque_leaf_no:
            return {
                'name': 'Cheque Cancel',
                'type': 'ir.actions.act_window',
                'res_model': 'cheque.nullify.purpose',
                'view_mode': 'form',
                'view_id': self.env.ref('kg_cheque_print.view_form_cheque_nullify').id,
                'target': 'new',
                'context': {
                    'default_message': 'Do You Want To Cancel This Cheque ?',
                    'active_id': self.id,
                    'active_model': self._name,
                    'default_payment_id': self.id
                },
            }

        return res


class ChequeNullify(models.TransientModel):

    _name = 'cheque.nullify.purpose'

    message = fields.Text(string="Message")
    payment_id = fields.Many2one('account.payment', string="Payment")
    reason_id = fields.Many2one('cheque.cancel.reason', string="Reason", required=True)
    voucher_id = fields.Many2one('journal.voucher', string="payment")

    def action_confirm(self):
        """Action to perform when 'Ok' is clicked."""
        user = self.env.user.name
        reason = self.reason_id.name
        record_id = self.payment_id or self.voucher_id
        cheque_no = record_id.cheque_leaf_no
        message = "Cheque %s Cancelled By %s Reason:  %s" % (cheque_no.name, user, reason)
        record_id.message_post(body=message)
        cheque_no.reasons = reason
        cheque_book = record_id.cheque_series
        cheque_book.message_post(body=message)
        cheque_no.status = 'cancel'
        return {'type': 'ir.actions.client', 'tag': 'reload'}


class ChequeCancelReason(models.Model):
    _name = 'cheque.cancel.reason'
    _rec_name = 'name'

    name = fields.Char(string="Name")