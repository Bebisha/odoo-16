# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class BusinessPartnerLedger(models.TransientModel):
    _name = 'business.partner.ledger'
    _description = "Business Partner Ledger"

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    partner_ids = fields.Many2many('res.partner', string="Partner")
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)

    def print_ledger_pdf(self):
        ledger_list = []
        partners = self.partner_ids
        if not partners:
            partners = self.env['res.partner'].search([])
        for partner in partners:
            invoice_id = self.env['account.move'].search(
                [('partner_id', '=', partner.id), ('move_type', '=', 'out_invoice'),
                 ('state', '=', 'posted')])
            total_invoice = sum(invoice_id.mapped('amount_total'))
            partner_ledger = {
                'partner_id': partner.name,
                'partner_group': partner.business_group_id.name,
                'opening_balance': total_invoice,
                'ledger': {}
            }
            ledger = self.env['account.move.line'].search(
                [('date', '>', self.date_from), ('date', '<=', self.date_to),
                 ('company_id', '=', self.company_id.id),
                 ('account_id.account_type', 'in', ('asset_receivable', 'liability_payable')),
                 ('account_id', 'in', [16, 59, 102, 145, 8, 51, 94, 137]),
                 ('partner_id', '=', partner.id), ('parent_state', '=', 'posted')])

            ledger_partner = []

            for i in ledger:
                date = i.move_id.date
                debit = i.debit
                credit = i.credit
                ledger_partner.append({'date': date.strftime('%d/%m/%Y'),
                                       'name': i.ref if i.ref else i.move_name,
                                       'debit': debit,
                                       'credit': credit,
                                       })
            partner_ledger['ledger'] = ledger_partner
            if partner_ledger['ledger']:
                ledger_list.append(partner_ledger)

        data = {
            'form': self.read()[0],
            'ledger_list': ledger_list,
            'currency': self.company_id.currency_id.name
        }
        return self.env.ref('kg_reports.action_business_partner_ledger_report').report_action(self, data=data)
