from odoo import api, fields, models, _
from datetime import date


class PgBulkPay(models.Model):
    _name = 'pg.bulk.pay'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Payment Gateway Bulk Payment'
    _order = 'id desc'

    name = fields.Char("Name", required=True)
    paid_amount = fields.Monetary("Paid Amount", compute="compute_paid_amount")
    payment_gateway_ids = fields.Many2many('payment.gateway', copy=False)
    ecom_payment_gateway_ids = fields.Many2many('ecom.payment.gateway', copy=False)
    date_from = fields.Datetime(string="Date From", required=False)
    date_to = fields.Datetime(string="Date To", required=False)
    gateway_partner_id = fields.Many2one('res.partner', string='Payment Gateway',  domain="[('is_gateway', '=', True)]")
    move_ids = fields.Many2many('account.move', copy=False)
    state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('canceled', 'Canceled')], default='draft')
    database = fields.Selection([('ecom', 'ECOM'), ('group_gift', 'Group Gift')], default='ecom')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)

    @api.depends('payment_gateway_ids', 'payment_gateway_ids.paid_amount')
    def compute_paid_amount(self):
        for rec in self:
            rec.paid_amount = sum(rec.payment_gateway_ids.mapped('paid_amount'))

    def action_fetch_transaction(self):
        self.payment_gateway_ids = False
        self.ecom_payment_gateway_ids = False
        if self.database == 'ecom':
            domain = [('is_journal_created', '=', True)]
            if self.date_from:
                domain.append(('date_placed', '>=', self.date_from))
            if self.date_to:
                domain.append(('date_placed', '<=', self.date_to))
            ecom_gateways = self.env['ecom.orders'].search(domain).mapped('ecom_payment_gateway_id')
            if self.gateway_partner_id:
                transactions = ecom_gateways.filtered(lambda x: x.partner_id.id == self.gateway_partner_id.id and x.payment_status == 'paid' and not x.entry_created)
            else:
                transactions = ecom_gateways.filtered(lambda x: x.payment_status == 'paid' and not x.entry_created)
            self.ecom_payment_gateway_ids = transactions.ids
        else:
            domain = []
            if self.date_from:
                domain.append(('created_on', '>=', self.date_from))
            if self.date_to:
                domain.append(('created_on', '<=', self.date_to))
            if self.gateway_partner_id:
                transactions = self.env['payment.gateway'].search(domain).filtered(lambda x:x.partner_id.id == self.gateway_partner_id.id and x.payment_status == 'paid' and not x.entry_created)
            else:
                transactions = self.env['payment.gateway'].search(domain).filtered(lambda x:x.payment_status == 'paid' and not x.entry_created)
            self.payment_gateway_ids = transactions.ids

    def action_view_journal_entries(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': "{'create': False}"
        }

    def action_reset(self):
        self.state = 'draft'
        self.payment_gateway_ids = False
        self.ecom_payment_gateway_ids = False

    def action_cancel(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.state = 'canceled'
        if self.database == 'ecom':
            self.ecom_payment_gateway_ids.write({'entry_created': False})
        else:
            self.payment_gateway_ids.write({'entry_created': False})

    def action_bulk_pay(self):
        for i in self:
            if i.database == 'ecom':
                paid_amount = sum(i.ecom_payment_gateway_ids.mapped('paid_amount'))
                payment_gateway_fees = sum(i.ecom_payment_gateway_ids.mapped('payment_gateway_fees'))
                total_tax_amount = sum(i.ecom_payment_gateway_ids.mapped('vat_amount'))
                payment_journal = i.gateway_partner_id.journal_id
                payment_gateway_fees_ac_id = i.gateway_partner_id.gateway_fee_ac_id
                vat_in_ac_id = i.gateway_partner_id.payment_vat_input_ac.id
                checkout_account = i.gateway_partner_id.ecom_checkout_account_id.id
            else:
                paid_amount = sum(i.payment_gateway_ids.mapped('paid_amount'))
                payment_gateway_fees = sum(i.payment_gateway_ids.mapped('payment_gateway_fees'))
                total_tax_amount = sum(i.payment_gateway_ids.mapped('vat_amount'))
                payment_journal = i.gateway_partner_id.group_gift_journal_id
                payment_gateway_fees_ac_id = i.gateway_partner_id.group_gift_gateway_fee_ac_id
                vat_in_ac_id = i.gateway_partner_id.tax_account_id.id
                checkout_account = i.gateway_partner_id.checkout_account_id.id

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'ref': i.name + "[Payment received in the bank]",
                'journal_id': payment_journal.id,
                'date': date.today(),
                'line_ids': [
                    (0, 0, {
                        'name': 'Bank',
                        'account_id': int(payment_journal.default_account_id.id),
                        'partner_id': i.gateway_partner_id.id,
                        'debit': paid_amount - (payment_gateway_fees + total_tax_amount),
                        'credit': 0.0
                    }),
                    (0, 0, {
                        'name': 'Payment Gateway fees',
                        'account_id': int(payment_gateway_fees_ac_id.id),
                        'partner_id': i.gateway_partner_id.id,
                        'debit': payment_gateway_fees,
                        'credit': 0.0,
                    }),
                    (0, 0, {
                        'name': 'VAT Input',
                        'account_id': int(vat_in_ac_id),
                        'partner_id': i.gateway_partner_id.id,
                        'debit': total_tax_amount,
                        'credit': 0.0
                    }),

                    (0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': checkout_account,
                        'partner_id': i.gateway_partner_id.id,
                        'debit': 0.00,
                        'credit': paid_amount
                    }),
                ]
            })
            # move.action_post() #manual posting
            i.move_ids |= move
            i.state = 'posted'
            if i.database == 'ecom':
                i.ecom_payment_gateway_ids.write({'entry_created': True})
                ecom_orders = self.env['ecom.orders'].search([('ecom_payment_gateway_id', 'in', i.ecom_payment_gateway_ids.ids)])
                body = _('Payment Entry (%s) created', move.name)
                for ecom in ecom_orders:
                    ecom.message_post(body=body)
            else:
                i.payment_gateway_ids.write({'entry_created': True})

