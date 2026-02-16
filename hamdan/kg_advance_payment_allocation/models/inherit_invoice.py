from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging
from datetime import date, datetime, timedelta
from odoo.exceptions import Warning


class AccountMoveInherit(models.Model):
    _inherit = 'account.payment'

    sales_person = fields.Many2one('res.users', 'Sale Person', default=lambda self: self.env.user)

    # self.write({'state': 'posted'})

    # def od_action_open_reconcile_2(self):
    #
    #     payment_vals = []
    #     partner = False
    #     def_id = False
    #     company = False
    #     for data in self:
    #
    #
    #         if partner != data.partner_id.id and partner != False:
    #             raise ValidationError(_('Selected Payments are of different Partners'))
    #
    #         if data.is_reconciled:
    #             raise ValidationError(_('Already Reconciled'))
    #
    #         val_1 = 0
    #         for line in self.line_ids:
    #             if line.debit == 0:
    #                 val_1 = line.id
    #         debit = self.env['account.partial.reconcile'].search([('credit_move_id', '=', val_1)])
    #         amount_bal=0
    #         for val in debit:
    #             amount_bal += val.debit_amount_currency
    #         payment_vals.append({
    #                              'name': data.name,
    #                              'date': data.date,
    #                              'memo': data.ref,
    #                              'move_line_id':val_1,
    #                              'amount': data.amount if not debit else data.amount - amount_bal})
    #
    #         inv_vals = []
    #         partner = data.partner_id.id
    #         def_id =data.id
    #         company = data.company_id.id
    #         invoice = self.env['account.move'].search([('partner_id', '=', data.partner_id.id),('payment_state','in',['partial','not_paid','in_payment']),
    #                                                    ('amount_residual','!=',0.0),('state','in',['posted'])])
    #
    #         for inv in invoice:
    #             val_2 = 0
    #             for line in inv.line_ids:
    #                 if line.credit == 0:
    #                     val_2 = line.id
    #             inv_vals.append({'inv_amount': inv.amount_total,
    #                                      'name': inv.name,
    #                                      'inv_date': inv.invoice_date,
    #                                      'move_line_id': val_2,
    #                                      'date_due': inv.invoice_date_due,
    #                                      'inv_unallocated_amount': inv.amount_residual,
    #
    #                                  })
    #
    #     return {
    #         'name': 'Payment',
    #         'res_model': 'payment.allocation.wizard',
    #         'type': 'ir.actions.act_window',
    #         'context': {'default_partner_id': partner,
    #                     'default_payment_id': def_id,
    #                     'default_payment_type':data.payment_type,
    #                     'default_balnc_paymnt_amnt': data.amount if not debit else data.amount - amount_bal,
    #                     'default_payment_allocation_ids': payment_vals,
    #                     'default_invoice_allocation_ids': inv_vals,
    #                     'default_company_id': company,
    #
    #
    #                     },
    #         'view_type': 'form',
    #         'view_mode': 'form,list',
    #         }

    def action_open_payment_wizard(self):
        payment_vals = []
        partner = False
        def_id = False
        company = False
        inv_vals = []
        journal_vals = []
        for data in self:
            if partner != data.partner_id.id and partner != False:
                raise ValidationError(_('Selected Payments are of different Partners'))

            if data.is_reconciled:
                raise ValidationError(_('Already Reconciled'))

            val_1 = 0
            for line in self.line_ids:
                # Exta condition added (inbound/outbound)
                if self.payment_type == 'inbound':
                    if line.debit == 0:
                        val_1 = line.id
                if self.payment_type == 'outbound':
                    if line.credit == 0:
                        val_1 = line.id
            debit = self.env['account.partial.reconcile'].search([('credit_move_id', '=', val_1)])
            amount_bal = 0
            for val in debit:
                amount_bal += val.debit_amount_currency

            payment_vals.append({
                'name': data.name,
                'date': data.date,
                'memo': data.ref,
                'move_line_id': val_1,
                'amount': data.amount if not debit else data.amount - amount_bal})

            partner = data.partner_id.id
            def_id = data.id
            company = data.company_id.id
            inv_ids_dict = {}
            domain = [('partner_id', '=', data.partner_id.id),
                                                       ('payment_state', 'in', ['partial', 'not_paid', 'in_payment']),
                                                       ('amount_residual', '!=', 0.0), ('state', 'in', ['posted'])]
            if self.payment_type == "outbound":
                domain.append(('move_type', '=', 'in_invoice'))
            else:
                domain.append(('move_type', '=', 'out_invoice'))

            invoice = self.env['account.move'].search(domain)
            for inv in invoice:
                val_2 = 0
                # for line in inv.line_ids:
                #     # Extra codition added for(out_invoice/in_invoice)
                #     if line.move_id.move_type == 'out_invoice':
                #         if line.credit == 0:
                #             val_2 = line.id
                #     elif line.move_id.move_type == 'in_invoice':
                #         if line.debit == 0:
                #             val_2 = line.id



                if inv.move_type == 'out_invoice':
                    if inv.line_ids.filtered(lambda l: l.credit == 0):
                        val_2 = inv.line_ids.filtered(lambda l: l.credit == 0)[0].id
                elif inv.move_type == 'in_invoice':
                    if inv.line_ids.filtered(lambda l: l.debit == 0):
                        val_2 = inv.line_ids.filtered(lambda l: l.debit == 0)[0].id
                # if inv.id not in inv_ids_dict:

                inv_vals.append({'inv_amount': abs(inv.amount_total),
                                 'name': inv.name,
                                 'inv_date': inv.invoice_date,
                                 'move_line_id': val_2,
                                 'date_due': inv.invoice_date_due,
                                 'inv_unallocated_amount': abs(inv.amount_residual_signed),
                                 'ref': inv.ref
                                 })
                    # inv_ids_dict[inv.id] = True
            journal_entries = self.env['account.move.line'].search(
                [('partner_id', '=', data.partner_id.id), ('move_id.state', '=', 'posted'),
                 ('move_id.move_type', '=', 'entry'), ('amount_residual', '!=', 0.0)])
            val_2 = 0
            if self.payment_type == "outbound":
                journal_entries = journal_entries.filtered(lambda l: l.account_id.account_type == 'liability_payable')
            else:
                journal_entries = journal_entries.filtered(lambda l: l.account_id.account_type == 'asset_receivable')
            for jv in journal_entries:
                if jv.move_id.journal_id.is_opening_balance == True:
                    inv_vals.append({'inv_amount': abs(jv.amount_currency),
                                     'name': '{} [{}]'.format(jv.move_id.name, jv.name),
                                     'inv_date': jv.move_id.date,
                                     'move_line_id': jv.id,
                                     'date_due': jv.move_id.invoice_date_due,
                                     'inv_unallocated_amount': abs(jv.amount_residual),
                                     'ref': jv.move_id.ref

                                     })

        return {
            'name': 'Payment',
            'res_model': 'payment.allocation.wizard',
            'type': 'ir.actions.act_window',
            'context': {'default_partner_id': partner,
                        'default_payment_id': def_id,
                        'default_payment_type': data.payment_type,
                        'default_balnc_paymnt_amnt': data.amount if not debit else data.amount - amount_bal,
                        'default_payment_allocation_ids': payment_vals,
                        'default_invoice_allocation_ids': inv_vals,
                        'default_company_id': company,
                        # 'default_journal_allocation_ids': journal_vals

                        },
            'view_type': 'form',
            'view_mode': 'form,list',
            'target': 'new'}
