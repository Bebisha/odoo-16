# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.tools import frozendict


class MoveInherit(models.Model):
    _inherit = 'account.move'

    partner_location_id = fields.Many2one('stock.location', string='Partner Location')
    location_id = fields.Many2one('res.country.state', string='Place of Departure', help='From Location')
    current_location_id = fields.Many2one('res.country.state', string="Place of Report", help='To Location')
    stop_location_id = fields.Many2one('res.country.state', string="Stops (if any)")
    is_transport = fields.Boolean(string='Transport', related='company_id.transport')
    bank_id = fields.Many2one('res.bank', string='Bank Account')
    # invoice_bill_vat_id = fields.Many2one('account.tax', string='Invoice Bill Vat')
    job_card_id = fields.Many2one('job.card')
    contract_number = fields.Char('Contract Number', readonly=True)
    sale_document_no = fields.Many2one('transport.quotation', 'Document No.', readonly=1)
    hti_document_no = fields.Many2one('hti.journey', 'Document No.', readonly=1)
    sale_hti = fields.Selection([('sale_document_no', 'Sale Document'), ('hti_document_no', 'HTI Document')])

    # @api.onchange('invoice_bill_vat_id', 'invoice_line_ids')
    # def onchange_invoice_bill_vat_id(self):
    #
    #     for rec in self.invoice_line_ids:
    #         if self.invoice_bill_vat_id:
    #             rec.tax_ids = [(6, 0, self.invoice_bill_vat_id.ids)]

    @api.depends('invoice_payment_term_id', 'date', 'currency_id', 'amount_total_in_currency_signed', 'invoice_date_due')
    def _compute_needed_terms(self):
        for invoice in self:
            is_draft = invoice.id != invoice._origin.id
            invoice.needed_terms = {}
            invoice.needed_terms_dirty = True
            sign = 1 if invoice.is_inbound(include_receipts=True) else -1
            if invoice.is_invoice(True) and invoice.invoice_line_ids:
                if invoice.invoice_payment_term_id:
                    if is_draft:
                        tax_amount_currency = 0.0
                        untaxed_amount_currency = 0.0
                        for line in invoice.invoice_line_ids:
                            untaxed_amount_currency += line.price_subtotal
                            for tax_result in (line.compute_all_tax or {}).values():
                                tax_amount_currency += -sign * tax_result.get('amount_currency', 0.0)
                        untaxed_amount = untaxed_amount_currency
                        tax_amount = tax_amount_currency
                    else:
                        tax_amount_currency = invoice.amount_tax * sign
                        tax_amount = invoice.amount_tax_signed
                        untaxed_amount_currency = invoice.amount_untaxed * sign
                        untaxed_amount = invoice.amount_untaxed_signed
                    invoice_payment_terms = invoice.invoice_payment_term_id._compute_terms(
                        date_ref=invoice.date or fields.Date.today(),
                        currency=invoice.currency_id,
                        tax_amount_currency=tax_amount_currency,
                        tax_amount=tax_amount,
                        untaxed_amount_currency=untaxed_amount_currency,
                        untaxed_amount=untaxed_amount,
                        company=invoice.company_id,
                        sign=sign
                    )
                    for term in invoice_payment_terms:
                        key = frozendict({
                            'move_id': invoice.id,
                            'date_maturity': fields.Date.to_date(term.get('date')),
                            'discount_date': term.get('discount_date'),
                            'discount_percentage': term.get('discount_percentage'),
                        })
                        values = {
                            'balance': term['company_amount'],
                            'amount_currency': term['foreign_amount'],
                            'discount_amount_currency': term['discount_amount_currency'] or 0.0,
                            'discount_balance': term['discount_balance'] or 0.0,
                            'discount_date': term['discount_date'],
                            'discount_percentage': term['discount_percentage'],
                        }
                        if key not in invoice.needed_terms:
                            invoice.needed_terms[key] = values
                        else:
                            invoice.needed_terms[key]['balance'] += values['balance']
                            invoice.needed_terms[key]['amount_currency'] += values['amount_currency']
                else:
                    invoice.needed_terms[frozendict({
                        'move_id': invoice.id,
                        'date_maturity': fields.Date.to_date(invoice.invoice_date_due),
                        'discount_date': False,
                        'discount_percentage': 0
                    })] = {
                        'balance': invoice.amount_total_signed,
                        'amount_currency': invoice.amount_total_in_currency_signed,
                    }