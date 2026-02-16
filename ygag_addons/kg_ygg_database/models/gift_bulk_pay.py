import pytz

from odoo import api, fields, models, _
from datetime import date, datetime

from odoo.exceptions import UserError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT


class GiftBulkPay(models.Model):
    _name = 'gift.bulk.pay'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Gift Order Bulk Payment'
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
    group_gift_order_ids = fields.Many2many('group.gift.orders', copy=False)
    contribution_ids = fields.Many2many(
        "gift.contribution.line",
        copy=False,
        domain="[('contribution_line_id.order_status', '=', 'contribution_accounted')]",
    )
    date_from = fields.Date(string="Date From", required=False, default=_get_default_date_from)
    date_to = fields.Date(string="Date To", required=False, default=_get_default_date_to)
    move_ids = fields.Many2many('account.move', copy=False)
    state = fields.Selection([('draft', 'Draft'), ('posted', 'Posted'), ('canceled', 'Canceled')], default='draft')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, string="Company Currency")
    payment_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Payment Journal', domain="[('type', '=', 'bank')]",
        required=True, copy=False)
    payment_date = fields.Datetime(string="Payment Date", required=True)
    gateway_partner_id = fields.Many2one('res.partner', string='Payment Gateway',  domain="[('is_gateway', '=', True)]")

    def action_unselect(self):
        self.contribution_ids.write({'select_order': False})

    def action_select(self):
        self.contribution_ids.write({'select_order': True})

    def compute_contributions(self):
        domain = [('order_status', '=', 'accounted')]
        if self.date_from:
            domain.append(('created_on', '>=', self.date_from))
        if self.date_to:
            domain.append(('created_on', '<=', self.date_to))

        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise UserError(_("End date should be greater than start date!"))
            gg_orders = self.env['group.gift.orders'].search(domain)

            if self.gateway_partner_id:
                contributions = gg_orders.mapped('order_line').filtered(
                    lambda x: x.payment_gateway_id.settlement_id and x.payment_gateway_id.partner_id == self.gateway_partner_id and x.state in ['contributed', 'entry_created', 'entry_posted'] and (not x.move_id or x.move_id.state == 'cancel'))
            else:
                contributions = gg_orders.mapped('order_line').filtered(
                    lambda x: x.payment_gateway_id.settlement_id and x.state in ['contributed', 'entry_created', 'entry_posted'] and (not x.move_id or x.move_id.state == 'cancel'))
            if not contributions:
                raise UserError(_("There is no records to show."))
            self.contribution_ids = contributions.ids

    def action_select_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Select Ecom Orders to Pay',
            'view_mode': 'form',
            'res_model': 'select.ecom.order',
            'target': 'new',
            'context': {
                'default_gift_bulk_id': self.id,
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
        self.contribution_ids.write({'move_id': False})

    def action_cancel(self):
        self.move_ids.sudo().button_draft()
        self.move_ids.sudo().button_cancel()
        self.state = 'canceled'
        self.contribution_ids.sudo().mapped('move_id').button_draft()
        self.contribution_ids.sudo().mapped('move_id').button_cancel()

    def action_payment_received(self):
        for rec in self:
            if not rec.contribution_ids:
                raise UserError(('You cannot continue without contributions'))
            selected_lines = rec.contribution_ids.filtered(lambda x: x.select_order)
            gateway_partners = selected_lines.mapped('payment_gateway_id.partner_id')
            deferred_journal_id = self.env.company.deferred_journal_id.id
            deferred_receivable = self.env.company.deferred_receivable_id.id
            vals = []
            vals2 = []
            int_vals = []
            int_vals2 = []
            for partner in gateway_partners:
                contributions = selected_lines.filtered(lambda x: x.payment_gateway_id.partner_id.id == partner.id)
                if any(not x.payment_gateway_id.settlement_id for x in contributions):
                    raise UserError("You cannot continue without settlement id!")
                currencies = contributions.mapped('currency_id')
                com_contributions = contributions.filtered(lambda x: x.currency_id == self.env.company.currency_id)
                total_amount = sum(com_contributions.mapped('payment_gateway_id').mapped('receivable_amount'))
                line_amount = sum(com_contributions.mapped('amount'))
                total_process_fees = sum(com_contributions.mapped('payment_gateway_id').mapped('gateway_charge'))
                total_vat_amount = sum(com_contributions.mapped('payment_gateway_id').mapped('vat_gateway_charge'))
                base_process_fees = total_process_fees
                base_cur_line_amount = line_amount
                base_cur_amount = total_amount
                base_vat_amount = total_vat_amount

                for cur in currencies:
                    if cur != self.env.company.currency_id:
                        cur_orders = contributions.filtered(lambda x: x.currency_id.id == cur.id)
                        total_amount = sum(cur_orders.mapped('payment_gateway_id').mapped('receivable_amount'))
                        total_process_fees = sum(cur_orders.mapped('payment_gateway_id').mapped('gateway_charge'))
                        total_vat_amount = sum(cur_orders.mapped('payment_gateway_id').mapped('vat_gateway_charge'))

                        total_amount = cur._convert(
                            total_amount, self.env.company.currency_id, self.env.company, rec.payment_date.date())
                        line_amount = cur._convert(
                            line_amount, self.env.company.currency_id, self.env.company, rec.payment_date.date())
                        total_process_fees = cur._convert(
                            total_process_fees, self.env.company.currency_id, self.env.company, rec.payment_date.date())
                        total_vat_amount = cur._convert(
                            total_vat_amount, self.env.company.currency_id, self.env.company, rec.payment_date.date())

                        cur_line_amount = line_amount
                        cur_total_amount = total_amount
                        cur_total_process_fees = total_process_fees
                        cur_total_vat_amount = total_vat_amount

                        if cur != self.env.company.currency_id:
                            company = self.env['res.company'].search([('currency_id', '=', cur.id)], limit=1)
                            int_vals.append((0, 0, {
                                'name': 'Bank',
                                'account_id': int(company.sudo().gf_payment_journal_id.sudo().default_account_id.id),
                                'debit': cur_total_amount - (cur_total_process_fees + cur_total_vat_amount),
                                'partner_id': partner.id,
                                'currency_id': cur.id,
                                'amount_currency': cur_total_amount - (cur_total_process_fees + cur_total_vat_amount),
                                'credit': 0.0
                            }))
                            int_vals.append((0, 0, {
                                'name': 'Payment Gateway fees',
                                'account_id': partner.sudo().with_company(company).group_gift_gateway_fee_ac_id.id,
                                'partner_id': partner.id,
                                'debit': cur_total_process_fees,
                                'currency_id': cur.id,
                                'amount_currency': cur_total_process_fees,
                                'credit': 0.0,
                            }))
                            int_vals.append((0, 0, {
                                'name': 'VAT Input',
                                'account_id': partner.sudo().with_company(company).tax_account_id.id,
                                'partner_id': partner.id,
                                'debit': cur_total_vat_amount,
                                'currency_id': cur.id,
                                'amount_currency': cur_total_vat_amount,
                                'credit': 0.0
                            }))
                            int_vals.append((0, 0, {
                                'name': 'Receivable from Checkout',
                                'account_id': partner.sudo().with_company(company).checkout_account_id.id,
                                'partner_id': partner.id,
                                'debit': 0.00,
                                'currency_id': cur.id,
                                'amount_currency': - cur_total_amount,
                                'credit': cur_total_amount
                            }))
                            # movement of deferred
                            int_vals2.append(
                                (0, 0, {
                                    'name': 'Deferred Receivable',
                                    'account_id': int(deferred_receivable),
                                    'partner_id': partner.sudo().id,
                                    'debit': cur_line_amount,
                                    'credit': 0.0,
                                    'currency_id': cur.id,
                                    'amount_currency': cur_line_amount,
                                }))
                            int_vals2.append((0, 0, {
                                'name': 'Advance from Checkout - Group Gift',
                                'account_id': partner.sudo().with_company(company).advance_checkout_ac_id.id,
                                'partner_id': partner.sudo().id,
                                'credit': cur_line_amount,
                                'debit': 0.0,
                                'currency_id': cur.id,
                                'amount_currency': -1 * cur_line_amount,
                            }))

                            if int_vals:
                                int_move = self.env['account.move'].sudo().with_context(
                                default_company_id=company.id).with_company(company).create({
                                    'move_type': 'entry',
                                    'is_ygg_entry': True,
                                    'ref': "[Payment received in the bank]",
                                    'journal_id': company.sudo().gf_payment_journal_id.id,
                                    'date': rec.payment_date.date(),
                                    'line_ids': int_vals
                                })
                                rec.move_ids |= int_move.sudo()

                            if int_vals2:
                                int_move1 = self.env['account.move'].sudo().with_context(
                                default_company_id=company.id).with_company(company).create({
                                    'move_type': 'entry',
                                    'is_ygg_entry': True,
                                    'ref': "[Movement of balance from deferred account in " + company.name + "]",
                                    'journal_id': int(deferred_journal_id),
                                    'date': rec.payment_date.date(),
                                })
                                rec.move_ids |= int_move1.sudo()

                if partner.base_currency_id.id != self.env.company.currency_id.id:
                    base_cur_amount = self.env.company.currency_id._convert(
                        total_amount, partner.base_currency_id, self.env.company, rec.payment_date.date())
                    base_cur_line_amount = self.env.company.currency_id._convert(
                        line_amount, partner.base_currency_id, self.env.company, rec.payment_date.date())
                    base_process_fees = self.env.company.currency_id._convert(
                        total_process_fees, partner.base_currency_id, self.env.company, rec.payment_date.date())
                    base_vat_amount = self.env.company.currency_id._convert(
                        total_vat_amount, partner.base_currency_id, self.env.company, rec.payment_date.date())

                vals.append((0, 0, {
                    'name': 'Bank',
                    'account_id': int(rec.payment_journal_id.default_account_id.id),
                    'partner_id': partner.id,
                    'debit': total_amount - (total_process_fees + total_vat_amount),
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_cur_amount - (base_process_fees + base_vat_amount),
                    'credit': 0.0
                }))
                vals.append((0, 0, {
                    'name': 'Payment Gateway fees',
                    'account_id': partner.group_gift_gateway_fee_ac_id.id,
                    'partner_id': partner.id,
                    'debit': total_process_fees,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_process_fees,
                    'credit': 0.0,
                }))
                vals.append((0, 0, {
                    'name': 'VAT Input',
                    'account_id': partner.tax_account_id.id,
                    'partner_id': partner.id,
                    'debit': total_vat_amount,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': base_vat_amount,
                    'credit': 0.0
                }))
                vals.append((0, 0, {
                    'name': 'Receivable from Checkout',
                    'account_id': partner.checkout_account_id.id,
                    'partner_id': partner.id,
                    'debit': 0.00,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': - base_cur_amount,
                    'credit': total_amount
                }))
                # movement of deferred
                vals2.append(
                    (0, 0, {
                        'name': 'Deferred Receivable',
                        'account_id': int(deferred_receivable),
                        'partner_id': partner.id,
                        'debit': line_amount,
                        'credit': 0.0,
                        'currency_id': partner.base_currency_id.id,
                        'amount_currency': base_cur_line_amount,
                    }))
                vals2.append((0, 0, {
                    'name': 'Advance from Checkout - Group Gift',
                    'account_id': partner.with_company(self.env.company).advance_checkout_ac_id.id,
                    'partner_id': partner.id,
                    'credit': line_amount,
                    'debit': 0.0,
                    'currency_id': partner.base_currency_id.id,
                    'amount_currency': -1 * base_cur_line_amount,
                }))

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': "[Payment received in the bank]",
                'journal_id': self.payment_journal_id.id,
                'date': rec.payment_date.date(),
                'line_ids': vals
            })
            rec.move_ids |= move
            # move.action_post() #manual posting

            move1 = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': "[Movement of balance from deferred account in " + self.env.company.name + "]",
                'journal_id': int(deferred_journal_id),
                'date': rec.payment_date.date(),
                'line_ids': vals2
            })
            rec.move_ids |= move1
            rec.state = 'posted'
            if selected_lines.sudo().mapped('move_id'):
                selected_lines.sudo().mapped('move_id').sudo().button_draft()
                selected_lines.sudo().mapped('move_id').sudo().button_cancel()
            selected_lines.sudo().write({'move_id': move.sudo().id})
