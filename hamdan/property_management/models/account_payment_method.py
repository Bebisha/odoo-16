# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.osv import expression


class AccountPaymentMethodLine(models.Model):
    _inherit = "account.payment.method.line"

    is_check = fields.Boolean('Check')


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    property_contract_id = fields.Many2one('property.contract')
    cheque_series = fields.Many2one('cheque.leaf', string="Cheque Book", domain=[('state', '=', 'confirm')])
    journal_type = fields.Boolean(string="Journal Type")
    cheque_leaf_no = fields.Many2one('cheque.leaf.line', string="Cheque No.")
    cheque_payee_name = fields.Char('Payee Name')
    cheque_transaction_date = fields.Date(string="Cheque Date")

    @api.onchange('cheque_series')
    def _onchange_cheque_series(self):
        available_cheque_leaf = []
        if self.cheque_series:
            available_cheque_leaf = self.cheque_series.cheque_leaf_line_ids.filtered(lambda x: x.status == 'draft').ids
        return {
            'domain': {
                'cheque_leaf_no': [
                    ('id', 'in', available_cheque_leaf)
                ]
            }
        }

    # def action_create_payments(self):
    #     res = super(AccountPaymentRegister,self).action_create_payments()
    #     # res.property_contract_id =self.property_contract_id.id
    #
    #     return res

    def action_create_payments(self):
        payments = self._create_payments()
        payments.cheque_series = self.cheque_series.id
        payments.cheque_leaf_no = self.cheque_leaf_no.id
        payments.cheque_payee_name = self.cheque_payee_name
        payments.property_contract_id = self.property_contract_id.id
        payments.cheque_transaction_date = self.cheque_transaction_date
        self.cheque_leaf_no.status = 'issued'
        self.cheque_leaf_no.account_payment_id = payments.id

        if self._context.get('dont_redirect_to_payments'):
            return True

        action = {
            'name': _('Payments'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'context': {'create': False,
                        },
        }
        if len(payments) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': payments.id,
            })
        else:
            action.update({
                'view_mode': 'tree,form',
                'domain': [('id', 'in', payments.ids)],
            })
        return action

    @api.onchange('payment_method_line_id')
    def _onchange_payment_method_line_id(self):
        if self.payment_method_code == 'check_printing':
            docs = self.env['account.move'].browse(self.env.context.get('active_id'))
            self.cheque_payee_name = docs.partner_id.display_name


class AccountPayment(models.Model):
    _inherit = "account.payment"

    property_id = fields.Many2one('property.master')
    unit_id = fields.Many2one('property.master')
    is_real_estate = fields.Boolean('Is RealEstate', related='company_id.real_estate', readonly=1)


