from odoo import api, fields, models, _
import calendar
from datetime import date
import datetime

from odoo.exceptions import UserError


class UnrealisedCommission(models.Model):
    _name = 'unrealised.commission'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Unrealised Commission'
    _rec_name = 'vendor_id'

    def get_month(self):
        month = int(fields.Datetime.now().strftime('%m'))
        return str(month)

    def get_year(self):
        year = fields.Datetime.now().strftime('%Y')
        return year

    def get_years(self):
        year_list = []
        for i in range(2021, 2050):
            year_list.append((str(i), str(i)))
        return year_list

    vendor_id = fields.Many2one('res.partner', string="Merchant", domain="[('supplier_rank', '>', 0)]")
    product_type = fields.Selection(
        [('issuance', 'Issuance'), ('sold', 'Sold'), ('redemption', 'Redemption')])
    period_type = fields.Selection(
        [('period_start', 'Period Start'), ('period_end', 'Period End')], required=True)
    month = fields.Selection([('1', 'January'), ('2', 'February'),
                              ('3', 'March'), ('4', 'April'),
                              ('5', 'May'), ('6', 'June'),
                              ('7', 'July'), ('8', 'August'),
                              ('9', 'September'), ('10', 'October'),
                              ('11', 'November'), ('12', 'December')],
                             string='Month', required=True, default=get_month)
    year = fields.Selection(get_years, string='Year', default=get_year)
    state = fields.Selection(
        [('draft', 'Draft'), ('posted', 'Posted')], default='draft')
    start_date = fields.Date("Start Date")
    end_date = fields.Date("End Date")
    commission_amount = fields.Monetary("Commission Amount")
    currency_id = fields.Many2one('res.currency', string='Odoo Currency', default=lambda self: self.env.company.currency_id)
    ygg_orders_order = fields.Many2many('ygg.orders.order', string="YGG Sale Orders", compute="_compute_sale_orders")
    commission_line_ids = fields.One2many('ygg.commission.line', 'commission_conf_id', string="Commission Line")
    invoice_ids = fields.Many2many("account.move", copy=False)

    @api.onchange('month', 'year')
    def onchange_month(self):
        if self.month:
            month_date = date(int(self.year), int(self.month), 1)
            self.start_date = month_date.replace(day=1)
            self.end_date = month_date.replace(day=calendar.monthrange(month_date.year, month_date.month)[1])

    def _cron_unrealised_comm_start(self):
        unre_obj = self.env['unrealised.commission'].search([('period_type', '=', 'period_end')])
        today = datetime.date.today()
        month = today.month + 1 if today.month != 12 else 1
        year = today.year
        for rec in unre_obj:
            start_rec = rec.copy({'period_type': 'period_start',
                                  'month': str(month),
                                  'year': str(year),
                                  })
            move_ids = rec.invoice_ids.filtered(lambda x:x.state == 'posted')._reverse_moves(cancel=True)
            for m in move_ids:
                m.write({'ref': 'Reversal of ' + m.name})
                start_rec.invoice_ids |= m

    def _cron_unrealised_comm_end(self):
        today = datetime.date.today()
        month_date = date(int(today.year), int(today.month), 1)
        last_day_of_current_month = month_date.replace(day=calendar.monthrange(month_date.year, month_date.month)[1])
        first_day_of_current_month = today.replace(day=1)
        previous_month = today - datetime.timedelta(days=today.day)
        previous_start_date = datetime.datetime(previous_month.year, previous_month.month, 1)
        previous_end_date = datetime.datetime(previous_month.year, previous_month.month + 1, 1) - datetime.timedelta(days=1)
        order_lines = self.env['orders.order.line'].sudo().search([('order_id.created_on', '>=', first_day_of_current_month), ('order_id.created_on', '<=', last_day_of_current_month)])
        vendors = order_lines.mapped('retailer_id')
        for vendor in list(set(vendors)):
            vendor_lines = order_lines.filtered(lambda x: x.retailer_id.id == vendor.id)
            generic_vendor_lines = vendor_lines.filtered(lambda x: x.product_id.is_generic)
            non_generic_vendor_lines = vendor_lines.filtered(lambda x: not x.product_id.is_generic)
            unre_obj = self.env['unrealised.commission'].search([('vendor_id', '=', vendor.id), ('period_type', '=', 'period_start'),
                                                                 ('start_date', '<=', previous_start_date),
                                                                 ('end_date', '>=', previous_end_date),])
            non_current_commission = sum(non_generic_vendor_lines.mapped('commission_amount'))
            generic_current_commission = sum(generic_vendor_lines.mapped('commission_amount'))
            non_redeemed_order_lines = non_generic_vendor_lines.filtered(lambda x: x.redemption_date and first_day_of_current_month <= x.redemption_date <= last_day_of_current_month)
            generic_redeemed_order_lines = generic_vendor_lines.filtered(lambda x: x.redemption_date and first_day_of_current_month <= x.redemption_date <= last_day_of_current_month)
            non_redeemed_commission = sum(non_redeemed_order_lines.mapped('commission_amount'))
            generic_redeemed_commission = sum(generic_redeemed_order_lines.mapped('commission_amount'))
            if unre_obj:
                current_balance = sum(unre_obj.mapped('commission_amount'))
                non_total_amount = non_current_commission - non_redeemed_commission
                generic_total_amount = generic_current_commission - generic_redeemed_commission
                total_amount = current_balance + non_total_amount - generic_total_amount
                if total_amount:
                    unrealised_obj = self.env['unrealised.commission'].create({'period_type': 'period_end',
                                                                               'month': str(today.month),
                                                                               'year': str(today.year),
                                                                               'commission_amount': total_amount,
                                                                               'vendor_id': vendor.id,
                                                                               'product_type': 'redemption',
                                                                               })
                    unrealised_obj.action_create_move_entry(non_total_amount, generic_total_amount)
            else:
                non_total_amount = non_current_commission - non_redeemed_commission
                generic_total_amount = generic_current_commission - generic_redeemed_commission
                total_amount = non_total_amount - generic_total_amount
                if total_amount:
                    unrealised_obj = self.env['unrealised.commission'].create({'period_type': 'period_end',
                                                                               'month': str(today.month),
                                                                               'year': str(today.year),
                                                                               'commission_amount': total_amount,
                                                                               'vendor_id': vendor.id,
                                                                               'product_type': 'redemption',
                                                                               })
                    unrealised_obj.action_create_move_entry(non_total_amount, generic_total_amount)

    def action_create_move_entry(self, non_total_amount, generic_total_amount):
        vals = []
        if self.vendor_id.get_currency_account('clearing'):
            if self.period_type == 'period_end':
                vals.append((0, 0, {
                    'name': 'Control Vendor',
                    'partner_id': self.vendor_id.id,
                    'account_id': self.vendor_id.get_currency_account('clearing'),
                    'price_unit': -(non_total_amount + generic_total_amount),
                    'amount_currency': 1 * (non_total_amount + generic_total_amount),
                    'display_type': 'cogs',
                }))
                if non_total_amount:
                    vals.append((0, 0, {
                        'name': 'Non-Generic Unrealised Commission',
                        'partner_id': self.vendor_id.id,
                        'account_id': self.env.company.unrealised_acc_id.id,
                        'price_unit': non_total_amount,
                        'amount_currency': -1 * non_total_amount,
                        'display_type': 'cogs',
                    }))
                if generic_total_amount:
                    vals.append((0, 0, {
                        'name': 'Generic Unrealised Commission',
                        'partner_id': self.vendor_id.id,
                        'account_id': self.env.company.generic_unrealised_acc_id.id,
                        'price_unit': generic_total_amount,
                        'amount_currency': -1 * generic_total_amount,
                        'display_type': 'cogs',
                    }))
            else:
                if generic_total_amount:
                    vals.append((0, 0, {
                        'name': 'Generic Unrealised Commission',
                        'partner_id': self.vendor_id.id,
                        'account_id': self.env.company.generic_unrealised_acc_id.id,
                        'price_unit': -generic_total_amount,
                        'amount_currency': 1 * generic_total_amount,
                        'display_type': 'cogs',
                    }))
                if non_total_amount:
                    vals.append((0, 0, {
                        'name': 'Non-Generic Unrealised Commission',
                        'partner_id': self.vendor_id.id,
                        'account_id': self.env.company.unrealised_acc_id.id,
                        'price_unit': -non_total_amount,
                        'amount_currency': 1 * non_total_amount,
                        'display_type': 'cogs',
                    }))

                vals.append((0, 0, {
                    'name': 'Control Vendor',
                    'partner_id': self.vendor_id.id,
                    'account_id': self.vendor_id.get_currency_account('clearing'), #replaced control vendor,
                    'price_unit': (non_total_amount + generic_total_amount),
                    'amount_currency': -1 * (non_total_amount + generic_total_amount),
                    'display_type': 'cogs',
                }))

            journal = int(self.env.company.comm_journal_id.id)

            move = self.env['account.move'].create({
                'ref': self.vendor_id.name +'- Unrealised Commission entry' if self.vendor_id else ' Unrealised Commission entry',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'currency_id': self.env.company.currency_id.id,
                'journal_id': journal,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            # move.action_post() #manual posting
            self.invoice_ids |= move

            self.write({
            'state': 'posted',
            })

    def action_create_entry(self):
        vals = []
        commission = self.commission_amount
        if self.period_type == 'period_end':
            vals.append((0, 0, {
                'name': 'Control Vendor',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.get_currency_account('clearing'),
                'price_unit': -commission,
                'amount_currency': 1 * commission,
                'display_type': 'cogs',
            }))
            vals.append((0, 0, {
                'name': 'Non-Generic Unrealised Commission',
                'partner_id': self.vendor_id.id,
                'account_id': self.env.company.unrealised_acc_id.id,
                'price_unit': commission,
                'amount_currency': -1 * commission,
                'display_type': 'cogs',
            }))

        else:

            vals.append((0, 0, {
                'name': 'Non-Generic Unrealised Commission',
                'partner_id': self.vendor_id.id,
                'account_id': self.env.company.unrealised_acc_id.id,
                'price_unit': -commission,
                'amount_currency': 1 * commission,
                'display_type': 'cogs',
            }))
            vals.append((0, 0, {
                'name': 'Control Vendor',
                'partner_id': self.vendor_id.id,
                'account_id': self.vendor_id.get_currency_account('clearing'), #replaced control vendor,
                'price_unit': commission,
                'amount_currency': -1 * commission,
                'display_type': 'cogs',
            }))

        journal = int(self.env.company.comm_journal_id.id)

        move = self.env['account.move'].create({
            'ref': self.vendor_id.name +'- Unrealised Commission entry' if self.vendor_id else ' Unrealised Commission entry',
            'move_type': 'entry',
            'is_ygg_entry': True,
            'currency_id': self.env.company.currency_id.id,
            'journal_id': journal,
            'date': fields.Date.today(),
            'line_ids': vals,
        })
        # move.action_post() #manual posting
        self.invoice_ids |= move

        self.write({
        'state': 'posted',
        })

    def view_invoice(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entry',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.invoice_ids.ids)],
            'res_model': 'account.move',
            'context': "{'create': False}"
        }

