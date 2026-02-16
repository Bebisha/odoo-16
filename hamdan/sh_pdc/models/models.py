# Copyright (C) Softhealer Technologies.

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class AccountInvoiceLine(models.Model):
    _inherit = "account.move.line"

    pdc_id = fields.Many2one('pdc.wizard')
    allocated_amount = fields.Monetary(string='Allocated Amount', default=0.0)

    def _create_reconciliation_partials(self):
        """Override original function"""
        reconcile_vals = []
        for line in self:
            if line.allocated_amount:
                allocated_amount = line.currency_id.compute(line.allocated_amount, line.company_id.currency_id)
                allocated_amount_currency = line.allocated_amount
            else:
                allocated_amount = line.amount_residual
                allocated_amount_currency = line.amount_residual_currency
            reconcile_vals.append({
                'record': line,
                'balance': line.balance,
                'amount_currency': line.amount_currency,
                'amount_residual': allocated_amount,
                'amount_residual_currency': allocated_amount_currency,
                'company': line.company_id,
                'currency': line.currency_id,
                'date': line.date,
                'reconciled': line.reconciled,
            })

        partials_vals_list, exchange_data = self._prepare_reconciliation_partials(reconcile_vals)
        partials = self.env['account.partial.reconcile'].create(partials_vals_list)

        # ==== Create exchange difference moves ====
        for index, exchange_vals in exchange_data.items():
            partials[index].exchange_move_id = self._create_exchange_difference_move(exchange_vals)

        return partials


class AccountInvoice(models.Model):
    _inherit = "account.move"

    def create_pdc(self):
        return {
            'name': _("PDC Payment"),
            'view_mode': 'form',
            'view_type': 'form',
            'res_model': 'pdc.wizard',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_payment_amount': self.amount_residual_signed,
                'default_invoice_id': self.id,
            }
        }

    def open_pdc_payment(self):
        [action] = self.env.ref('sh_pdc.sh_pdc_payment_menu_action').read()
        action['domain'] = [('id', 'in', self.pdc_payment_ids.ids)]
        return action

    def _compute_pdc_payment(self):
        for rec in self:
            rec.pdc_payment_count = len(self.pdc_payment_ids)

    pdc_id = fields.Many2one('pdc.wizard')
    pdc_payment_ids = fields.Many2many('pdc.wizard', compute='_compute_pdc_payment_invoice')
    pdc_payment_count = fields.Integer("Pdc payment count", compute='_compute_pdc_payment')
    total_pdc_payment = fields.Monetary("Total ", compute='_compute_total_pdc')
    total_pdc_pending = fields.Monetary("Total Pending", compute='_compute_total_pdc')
    total_pdc_cancel = fields.Monetary("Total Cancel", compute='_compute_total_pdc')
    total_pdc_received = fields.Monetary("Total Received", compute='_compute_total_pdc')
    cheque_date = fields.Date(string="Cheque Date")

    @api.depends('pdc_payment_ids')
    def _compute_total_pdc(self):
        for rec in self:
            rec.total_pdc_payment = 0.0
            rec.total_pdc_pending = 0.0
            rec.total_pdc_cancel = 0.0
            rec.total_pdc_received = 0.0
            if rec.pdc_payment_ids:
                for pdc_payment in rec.pdc_payment_ids:
                    if pdc_payment.state in ('done'):
                        rec.total_pdc_received += pdc_payment.payment_amount
                    elif pdc_payment.state in ('cancel'):
                        rec.total_pdc_cancel += pdc_payment.payment_amount
                    else:
                        rec.total_pdc_pending += pdc_payment.payment_amount
            rec.total_pdc_payment = rec.total_pdc_pending + rec.total_pdc_received + rec.total_pdc_cancel

    def _compute_pdc_payment_invoice(self):
        self.pdc_payment_ids = False
        for move in self:
            invoice_pdc = self.env["pdc.wizard"].search([('invoice_id', '=', move.id)])
            pdcs = self.env["pdc.wizard"].search([('kg_invoice_ids', 'in', move.id), ('state', '!=', 'draft')])
            if pdcs or invoice_pdc.ids:
                move.pdc_payment_ids = [(6, 0, pdcs.ids + invoice_pdc.ids)]


class AccountPaymentInherited(models.Model):
    _inherit = "account.payment"

    show_cheque = fields.Boolean("Show Cheque", default=False)

    # def action_post(self):
    #     if self.show_cheque:
    #         if self.env['pdc.wizard'].search([('payment_id', '=', self.id)]).state != 'done':
    #             raise UserError("You cannot confirm this Payment as the Cheque is not Fully Validated")
    #     res = super(AccountPaymentInherited, self).action_post()
    #     return res
    #
    # def cheque_payment(self):
    #     if not self.partner_id:
    #         raise UserError('Please Select a Customer before Proceeding')
    #     vals = {
    #         'partner_id': self.partner_id.id,
    #         'payment_amount': self.amount,
    #         'payment_type': 'send_money' if self.payment_type == 'outbound' else 'receive_money',
    #         'journal_id': self.journal_id.id,
    #         'payment_date': self.date,
    #         'payment_id': self.id,
    #         'due_date': self.date,
    #         'cheque_date': self.date,
    #         # 'currency_id': self.currency_id.id,
    #         'memo': self.ref,
    #         'name_on_cheque': self.partner_id.name
    #     }
    #     cheque_id = self.env['pdc.wizard'].create(vals)
    #     self.show_cheque = True
    #
    # def action_view_cheque(self):
    #     cheque_id = self.env['pdc.wizard'].search([('payment_id', '=', self.id)]).id
    #     view_id = self.env.ref('sh_pdc.sh_pdc_payment_form_view').id
    #     result = {
    #         "type": "ir.actions.act_window",
    #         "res_model": "pdc.wizard",
    #         'res_id': cheque_id,
    #         'view_id': view_id,
    #         'view_mode': 'form',
    #     }
    #     return result
