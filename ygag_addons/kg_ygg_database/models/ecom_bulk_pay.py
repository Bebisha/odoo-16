import pytz

from odoo import api, fields, models, _
from datetime import date, datetime

from odoo.exceptions import UserError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT


class EcomBulkPay(models.Model):
    _name = 'ecom.bulk.pay'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Ecom Bulk Payment'
    _order = 'id desc'

    def _get_default_date_from(self):
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=0, minute=0, second=0, microsecond=0))
        display_date_result = start_date.date()
        return display_date_result

    def _get_default_date_to(self):
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=23, minute=59, second=59, microsecond=0))
        display_date_result = start_date.date()
        return display_date_result

    name = fields.Char("Name", required=True)
    ecom_order_ids = fields.Many2many('ecom.orders', copy=False, domain="[('payment_generated', '=', False), ('order_status', '=', 'accounted')]")
    date_from = fields.Date(string="Date From", required=False, default=_get_default_date_from)
    date_to = fields.Date(string="Date To", required=False, default=_get_default_date_to)
    move_ids = fields.Many2many('account.move', copy=False)
    state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('canceled', 'Canceled')], default='draft')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    payment_journal_id = fields.Many2one(comodel_name='account.journal', string='Payment Journal', required=True, copy=False, domain="[('type', '=', 'bank')]")
    payment_date = fields.Datetime(string="Payment Date", required=True)


    def action_select_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Select Ecom Orders to Pay',
            'view_mode': 'form',
            'res_model': 'select.ecom.order',
            'target': 'new',
            'context': {
                'default_ecom_bulk_id': self.id,
                'default_date_from': self.date_from,
            }
        }

    def action_view_journal_entries(self):
        tree_id = self.env.ref('kg_ygg_database.view_ygg_invoice_tree').id
        form_id = self.env.ref('account.view_move_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': "{'create': False}",
            'views': [(tree_id, 'tree'), (form_id, 'form')],
        }

    def action_reset(self):
        self.state = 'draft'

    def action_cancel(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.state = 'canceled'
        self.ecom_order_ids.write({'payment_generated': False})

    def action_payment_received(self):
        for rec in self:
            if not rec.ecom_order_ids:
                raise UserError(('Yoy cannot continue without orders'))
            if any(not x.ecom_payment_gateway_id.settlement_id for x in rec.ecom_order_ids):
                raise UserError(('Some selected orders do not have a settlement ID !'))
            gateway_partners = rec.ecom_order_ids.mapped('ecom_payment_gateway_id.partner_id')
            if not gateway_partners:
                raise UserError(('Payment Gateway partner is missing!'))
            vals = []
            val1 = []
            deferred_receivable = self.env.company.ecom_deferred_receivable_id.id
            deferred_journal_id = self.env.company.ecom_deferred_journal_id.id
            tot_amount = 0
            for partner in gateway_partners:
                ecom_orders = rec.ecom_order_ids.filtered(
                    lambda x: x.ecom_payment_gateway_id.partner_id.id == partner.id)
                if any(not x.ecom_payment_gateway_id.settlement_id for x in ecom_orders):
                    raise UserError("You cannot continue without settlement id!")
                currencies = ecom_orders.mapped('currency_id')
                total_amount = 0
                total_gateway_charge = 0
                total_tax_amount = 0
                base_total_amount = 0
                base_total_gateway_charge = 0
                base_total_tax_amount = 0
                for cur in currencies:
                    cur_orders = ecom_orders.filtered(lambda x: x.currency_id.id == cur.id)
                    for i in cur_orders:
                        total_amount += i.currency_id._convert(
                            i.ecom_payment_gateway_id.receivable_amount, self.env.company.currency_id, self.env.company,
                            rec.payment_date.date())
                        total_gateway_charge += i.currency_id._convert(
                            i.ecom_payment_gateway_id.gateway_charge, self.env.company.currency_id, self.env.company, rec.payment_date.date())
                        total_tax_amount += i.currency_id._convert(
                            i.ecom_payment_gateway_id.vat_gateway_charge, self.env.company.currency_id, self.env.company,
                            rec.payment_date.date())
                if partner.base_currency_id != self.env.company.currency_id.id:
                    base_total_amount = self.env.company.currency_id._convert(
                        total_amount, partner.base_currency_id, self.env.company, rec.payment_date.date())
                    base_total_gateway_charge = self.env.company.currency_id._convert(
                        total_gateway_charge, partner.base_currency_id, self.env.company, rec.payment_date.date())
                    base_total_tax_amount = self.env.company.currency_id._convert(
                        total_tax_amount, partner.base_currency_id, self.env.company,
                        rec.payment_date.date())

                vals.append((0, 0, {
                    'name': 'Bank',
                    'account_id': rec.payment_journal_id.default_account_id.id,
                    'partner_id': partner.id,
                    'debit': total_amount - (total_gateway_charge + total_tax_amount),
                    'credit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_total_amount - (base_total_gateway_charge + base_total_tax_amount),
                }))
                vals.append((0, 0, {
                    'name': 'Payment Gateway fees',
                    'account_id': partner.gateway_fee_ac_id.id,
                    'partner_id': partner.id,
                    'debit': total_gateway_charge,
                    'credit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_total_gateway_charge
                }))
                vals.append((0, 0, {
                    'name': 'VAT Input',
                    'account_id': partner.payment_vat_input_ac.id,
                    'partner_id': partner.id,
                    'debit': total_tax_amount,
                    'credit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_total_tax_amount
                }))
                vals.append((0, 0, {
                    'name': 'Receivable from Checkout',
                    'account_id': partner.white_checkout_account_id.id,
                    'partner_id': partner.id,
                    'debit': 0.00,
                    'credit': total_amount,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': -base_total_amount
                }))


                # movement of deferred
                val1.append((0, 0, {
                    'name': 'Deferred Receivable',
                    'account_id': int(deferred_receivable),
                    'partner_id': partner.id,
                    'debit': total_amount,
                    'credit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_total_amount,
                }))
                val1.append((0, 0, {
                    'name': 'Advance from Checkout - Normal Gift',
                    'account_id': partner.normal_gift_adv_acc_id.id,
                    'partner_id': partner.id,
                    'credit': total_amount,
                    'debit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': -1 * base_total_amount,
                }))
                tot_amount += base_total_amount

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': ",".join(rec.ecom_order_ids.mapped('name')) + "[Payment received in the bank]",
                'journal_id': rec.payment_journal_id.id,
                'inv_total': tot_amount,
                'date': rec.payment_date.date(),
                'line_ids': vals
            })
            rec.move_ids |= move
            # move.action_post() #manual posting

            move_2 = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': ",".join(rec.ecom_order_ids.mapped('name')) + "[Movement of balance from deferred account]",
                'journal_id': int(deferred_journal_id),
                'inv_total': tot_amount,
                'date': rec.payment_date.date(),
                'line_ids': val1
            })
            rec.move_ids |= move_2
            rec.state = 'posted'
            rec.ecom_order_ids.write({'payment_generated': True})
            for m in rec.ecom_order_ids:
                m.move_ids |= move
                m.move_ids |= move_2
