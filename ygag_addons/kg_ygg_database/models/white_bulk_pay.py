import pytz

from odoo import api, fields, models, _
from datetime import date, datetime

from odoo.exceptions import UserError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT


class WhiteBulkPay(models.Model):
    _name = 'white.bulk.pay'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'White Label Bulk Payment'
    _order = 'id desc'
    _rec_name = 'payment_journal_id'

    def _get_default_date_from(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=0, minute=0, second=0, microsecond=0))
        display_date_result = datetime.strftime(local_zone.localize(datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)).astimezone(
                pytz.utc), "%Y-%m-%d %H:%M:%S")
        return display_date_result

    def _get_default_date_to(self):
        user_tz = self.env.user.tz
        local_zone = pytz.timezone(user_tz)
        start_date = fields.Datetime.from_string(datetime.now().replace(hour=23, minute=59, second=59, microsecond=0))
        display_date_result = datetime.strftime(local_zone.localize(datetime.strptime(str(start_date), DEFAULT_SERVER_DATETIME_FORMAT)).astimezone(
                pytz.utc), "%Y-%m-%d %H:%M:%S")
        return display_date_result

    white_order_ids = fields.Many2many('white.label.order', copy=False, domain="[('order_status', '=', 'accounted'), ('state', '=', 'entry_created')]")
    date_from = fields.Datetime(string="Date From", required=False, default=_get_default_date_from)
    date_to = fields.Datetime(string="Date To", required=False, default=_get_default_date_to)
    move_ids = fields.Many2many('account.move', copy=False)
    state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('canceled', 'Canceled')], default='draft')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    payment_journal_id = fields.Many2one(comodel_name='account.journal', domain="[('type', '=', 'bank')]", string='Payment Journal', required=True, copy=False)
    payment_date = fields.Datetime(string="Payment Date")
    amount_total = fields.Monetary('Total', compute="compute_total_amount")
    amount_tax = fields.Monetary('Total Tax', compute="compute_total_amount")
    amount_handling_fee = fields.Monetary('Total Handling Fee', compute="compute_total_amount")

    @api.depends('white_order_ids', 'white_order_ids.amount_total', 'white_order_ids.amount_tax', 'white_order_ids.amount_handling_fee')
    def compute_total_amount(self):
        for rec in self:
            rec.amount_total = sum(rec.white_order_ids.mapped('amount_total'))
            rec.amount_tax = sum(rec.white_order_ids.mapped('amount_tax'))
            rec.amount_handling_fee = sum(rec.white_order_ids.mapped('amount_handling_fee'))

    def compute_orders(self):
        domain = [('order_status', '=', 'accounted'), ('state', '=', 'entry_created')]
        if self.date_from:
            domain.append(('sold_on', '>=', self.date_from))
        if self.date_to:
            domain.append(('sold_on', '<=', self.date_to))

        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise UserError(_("End date should be greater than start date!"))
            white_orders = self.env['white.label.order'].search(domain)
            if not white_orders:
                raise UserError(_("There is no records to show."))
            self.white_order_ids = white_orders.ids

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
        self.white_order_ids.write({'payment_generated': False})

    def action_payment_received(self):
        for rec in self:
            if not rec.white_order_ids:
                raise UserError(('You cannot continue without orders'))

            deferred_journal_id = self.env.company.white_deferred_journal_id.id
            deferred_receivable = self.env.company.white_deferred_receivable_id.id
            white_vat_input_acc_id = self.env.company.white_vat_input_acc_id.id

            payment_methods = rec.white_order_ids.mapped('order_items').mapped('payment_method_id')

            if any(not x.settlement_id for x in rec.white_order_ids.mapped('order_items')):
                    raise UserError("You cannot continue without settlement id!")

            vals = []
            deff_vals = []
            for pay in list(set(payment_methods)):
                pay_lines = rec.white_order_ids.mapped('order_items').filtered(
                    lambda x: x.payment_method_id.id == pay.id)
                redeemed_amount = sum(pay_lines.mapped('redeemed_amount'))
                paid_amount = sum(pay_lines.mapped('paid_amount'))
                gateway_charge = sum(pay_lines.mapped('gateway_charge'))
                vat_amount = sum(pay_lines.mapped('vat_amount'))
                currency = pay.currency_id

                com_redeemed_amount = redeemed_amount
                if redeemed_amount:
                    com_redeemed_amount = currency._convert(redeemed_amount, self.env.company.currency_id,
                                                            self.env.company, rec.payment_date.date())

                com_paid_amount = paid_amount
                if paid_amount:
                    com_paid_amount = currency._convert(paid_amount, self.env.company.currency_id, self.env.company,
                                                        rec.payment_date.date())

                com_gateway_charge = gateway_charge
                if gateway_charge:
                    com_handling_fee = currency._convert(gateway_charge, self.env.company.currency_id, self.env.company,
                                                         rec.payment_date.date())

                com_vat_amount = vat_amount
                if vat_amount:
                    com_vat_amount = currency._convert(vat_amount, self.env.company.currency_id, self.env.company,
                                                       rec.payment_date.date())

                # Payment received in the bank
                vals.append((0, 0, {
                    'name': 'Bank',
                    'account_id': rec.payment_journal_id.default_account_id.id,
                    'debit': (com_redeemed_amount + com_paid_amount) - (com_vat_amount + com_gateway_charge),
                    'credit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': (redeemed_amount + paid_amount) - (vat_amount + gateway_charge),
                }))
                vals.append((0, 0, {
                    'name': 'Payment Gateway fees',
                    'account_id': pay.partner_id.white_gateway_fee_ac_id.id,
                    'debit': com_gateway_charge,
                    'credit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': gateway_charge
                }))
                vals.append((0, 0, {
                    'name': 'VAT Input',
                    'account_id': white_vat_input_acc_id,
                    'debit': com_vat_amount,
                    'credit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': vat_amount
                }))

                if redeemed_amount:
                    vals.append((0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': pay.points_partner_id.white_checkout_account_id.id,
                        'partner_id': pay.points_partner_id.id,
                        'debit': 0.00,
                        'credit': com_redeemed_amount,
                        'currency_id': currency.id,
                        'amount_currency': - redeemed_amount
                    }))

                if paid_amount:
                    vals.append((0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': pay.partner_id.white_checkout_account_id.id,
                        'partner_id': pay.partner_id.id,
                        'debit': 0.00,
                        'credit': com_paid_amount,
                        'currency_id': currency.id,
                        'amount_currency': - paid_amount
                    }))

                # movement of deferred
                deff_vals.append((0, 0, {
                    'name': 'Deferred Receivable',
                    'account_id': deferred_receivable,
                    'debit': com_redeemed_amount + com_paid_amount,
                    'credit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': (redeemed_amount + paid_amount),
                }))
                if redeemed_amount:
                    deff_vals.append((0, 0, {
                        'name': 'Advance from Checkout - White Label Gift',
                        'account_id': pay.points_partner_id.white_label_adv_acc_id.id,
                        'partner_id': pay.points_partner_id.id,
                        'credit': com_redeemed_amount,
                        'debit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': -1 * redeemed_amount,
                    }))
                if paid_amount:
                    deff_vals.append((0, 0, {
                        'name': 'Advance from Checkout - White Label Gift',
                        'account_id': pay.partner_id.white_label_adv_acc_id.id,
                        'partner_id': pay.partner_id.id,
                        'credit': com_paid_amount,
                        'debit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': -1 * paid_amount,
                    }))

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': ",".join(rec.white_order_ids.mapped('name')) + "[Payment received in the bank]",
                'journal_id': rec.payment_journal_id.id,
                'date': rec.payment_date.date(),
                'line_ids': vals
            })
            rec.move_ids |= move
            rec.white_order_ids.write({'payment_generated': True})

            deff_move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': "[Movement of balance from deferred account in " + self.env.company.name + "]",
                'journal_id': deferred_journal_id,
                'date': rec.payment_date.date(),
                'line_ids': deff_vals
            })
            rec.move_ids |= deff_move

            for m in rec.white_order_ids:
                m.move_ids |= move
                m.move_ids |= deff_move
            rec.state = 'posted'
