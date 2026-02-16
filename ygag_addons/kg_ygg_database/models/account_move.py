from datetime import date, timedelta
from functools import lru_cache
from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    ygg_topup_id = fields.Many2one('ygg.topup')
    ygg_merchant_topup_id = fields.Many2one('ygg.merchant.topup')
    ygg_purchase_req_id = fields.Many2one('ygg.purchase.request')
    is_prepaid = fields.Boolean(default=False)
    ygg_payment_id = fields.Many2one('ygg.payment.table')
    gift_payment_id = fields.Many2one('gift.shop.corporate.corporatepayment')
    reward_order_ids = fields.Many2many('ygg.orders.order')
    my_reward_order_ids = fields.Many2many('my.rewards.order')
    ecom_order_ids = fields.Many2many('ecom.orders')
    group_gift_order_ids = fields.Many2many('group.gift.orders')
    legacy_order_ids = fields.Many2many('ygg.legacy.order')
    legacy_order_id = fields.Many2one('ygg.legacy.order')
    customer_name = fields.Char('Customer Name')
    is_intercompany = fields.Boolean('Is Inter-Company')
    group_gift_id = fields.Many2one('group.gift.orders', 'Group Gift')
    is_multi_currency = fields.Boolean('Is Multi Currency', compute="compute_multi_currency_id")
    forex_rate = fields.Selection([('sell_rate', 'Sell Rate'), ('buy_rate', 'Buy Rate'),
                                   ('default_rate', 'Default Rate')], default='default_rate', string="Forex Rate")
    comm_conf_id = fields.Many2one('ygg.commission.conf')
    inv_total = fields.Float('Invoice Total')
    is_ygg_entry = fields.Boolean(default=False, copy=False)
    ygg_payment_state = fields.Selection(
        [
            ('not_paid', 'Not Paid'),
            ('paid', 'Paid'),
            ('partial', 'Partially Paid'),
            ('nothing', 'Nothing to Pay'),
            ('cancel', 'Cancelled'),
        ],
        string="YGG Payment Status",
        compute='_compute_ygg_payment_state',
        tracking=True,
    )
    kg_delivery_date = fields.Date(string='Delivery Date', default=fields.Date.context_today, copy=False,
                                        readonly=True, states={'draft': [('readonly', False)]})

    contribution_line_id = fields.Many2one('gift.contribution.line', string='Contribution Line')

    apply_manual_currency_rate = fields.Boolean('Manual Currency Rate')
    technical_rate = fields.Float(
        digits=(12, 6),
        group_operator="avg",
        help='The rate of the currency to the currency of rate 1',
        string='Technical Rate',
    )
    manual_currency_rate = fields.Float(
        digits=(12, 6),
        compute="_compute_company_rate",
        inverse="_inverse_company_rate",
        group_operator="avg",
        help="The currency of rate 1 to the rate of the currency.",
    )

    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type in ('tree', 'form'):
            currency_name = (self.env['res.company'].browse(
                self._context.get('company_id')) or self.env.company).currency_id.name
            for field in [['manual_currency_rate', _('Unit per %s', currency_name)]]:
                node = arch.xpath("//form//field[@name='%s']" % field[0])
                if node:
                    node[0].set('string', field[1])
        return arch, view

    def _compute_company_rate(self):
        last_rate = self.env['res.currency.rate']._get_last_rates_for_companies(self.company_id | self.env.company)
        for rec in self:
            company = rec.company_id or self.env.company
            rec.manual_currency_rate = (rec.technical_rate or rec._get_latest_rate().rate or 1.0) / last_rate[company]

    @api.onchange('manual_currency_rate')
    def _inverse_company_rate(self):
        last_rate = self.env['res.currency.rate']._get_last_rates_for_companies(self.company_id | self.env.company)
        for rec in self:
            company = rec.company_id or self.env.company
            rec.technical_rate = rec.manual_currency_rate * last_rate[company]

    def _get_latest_rate(self):
        return self.currency_id.rate_ids.sudo().filtered(lambda x: (x.rate and x.company_id == (self.company_id or self.env.company) and x.name < fields.Date.today()
        )).sorted('name')[-1:]

    @api.depends('payment_state', 'amount_residual', 'move_type', 'state', 'company_id')
    def _compute_ygg_payment_state(self):
        for rec in self:
            if rec.move_type == 'entry' and rec.state == 'posted' and not rec.has_reconciled_entries:
                receivable_line = rec.line_ids.filtered(lambda line: line.account_id == line.partner_id.with_company(
                    rec.company_id).property_account_receivable_id and not line.reconciled)
                payable_line = rec.line_ids.filtered(lambda line: line.account_id == line.partner_id.with_company(
                    rec.company_id).property_account_payable_id and not line.reconciled)
                if not receivable_line and not payable_line:
                    rec.ygg_payment_state = 'nothing'
                else:
                    rec.ygg_payment_state = 'not_paid'
            elif rec.state == 'cancel':
                rec.ygg_payment_state = 'cancel'
            elif rec.has_reconciled_entries:
                rec.ygg_payment_state = 'paid'
            else:
                if rec.payment_state == 'partial':
                    rec.ygg_payment_state = 'partial'
                else:
                    rec.ygg_payment_state = 'not_paid'

    @api.depends('has_reconciled_entries', 'comm_conf_id')
    @api.onchange('has_reconciled_entries', 'comm_conf_id')
    def check_reconciled(self):
        if self.has_reconciled_entries and self.comm_conf_id:
            if self.comm_conf_id.state != 'paid':
                self.write({'state': 'paid'})

    def action_register(self):
        receivable_line = self.line_ids.filtered(lambda line: line.account_id == line.partner_id.with_company(self.company_id).property_account_receivable_id and not line.reconciled)
        payable_line = self.line_ids.filtered(lambda line: line.account_id == line.partner_id.with_company(self.company_id).property_account_payable_id and not line.reconciled)

        if self.ygg_purchase_req_id:
            if self.is_prepaid:
                payable_line = self.line_ids.filtered(lambda line: line.account_id == line.partner_id.with_company(self.company_id).property_account_payable_id and not line.reconciled)
            else:
                payable_line = self.line_ids.filtered(lambda line: line.account_id == self.env.company.inventory_payable_acc_id and not line.reconciled)

            amount = payable_line.amount_residual_currency
            if not payable_line or not amount:
                raise UserError("Nothing to reconcile!")
            line = payable_line
            account_type = 'payable'
        elif receivable_line:
            amount = receivable_line.amount_residual_currency
            line = receivable_line
            account_type = 'receivable'
        else:
            amount = payable_line.amount_residual_currency
            if not payable_line or not amount:
                raise UserError("Nothing to reconcile!")
            line = payable_line
            account_type = 'payable'
        return {
            'name': _('Register Payment'),
            'res_model': 'ygg.payment.register',
            'view_mode': 'form',
            'context': {
                'default_entry_id': self.id,
                'default_comm_conf_id': self.comm_conf_id.id,
                'default_entry_line_id': line.id,
                'default_currency_id': line.currency_id.id,
                'default_source_currency_id': line.currency_id.id,
                'default_is_prepaid': self.is_prepaid,
                'default_com_amount': line.base_residual_currency,
                'default_amount': amount,
                'default_journal_id': self.journal_id.id,
                'default_account_type': account_type,
                'default_source_amount': amount,
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    @api.onchange('partner_id')
    def onchange_partner(self):
        self.customer_name = self.partner_id.name

    @api.depends('invoice_line_ids')
    @api.onchange('invoice_line_ids')
    def compute_multi_currency_id(self):
        for i in self:
            if i.invoice_line_ids:
                i.is_multi_currency = True if True in i.invoice_line_ids.mapped('is_multi_currency') else False
            else:
                i.is_multi_currency = False

    def action_create_commission_entry(self):
        sales = list(set(self.invoice_line_ids.mapped('sale_line_ids').mapped('order_id')))

        for sale in sales:
            ygg_order = self.env['ygg.orders.order'].search([('sale_id', '=', sale.id)])
            vals = []
            for line in ygg_order.order_lines:
                if line.product_id.seller_ids:
                    commission = line.sub_total * line.product_id.seller_ids[0].commission_per / 100
                    sign = -1 if self.move_type == 'out_refund' else 1

                    vals.append((0, 0, {
                        'name': line.product_id.name,
                        'partner_id': line.product_id.seller_ids[0].partner_id.id,
                        'account_id': self.env.company.comm_revenue_acc_id.id,
                        'product_id': line.product_id.id,
                        'product_uom_id': line.product_id.uom_id.id,
                        'quantity': line.product_qty,
                        'price_unit': commission,
                        'amount_currency': -sign * commission,
                        'display_type': 'cogs',
                    }))
                    vals.append((0, 0, {
                        'name': line.product_id.name,
                        'partner_id': line.product_id.seller_ids[0].partner_id.id,
                        'account_id': self.env.company.unrealised_acc_id.id,
                        'product_id': line.product_id.id,
                        'product_uom_id': line.product_id.uom_id.id,
                        'quantity': line.product_qty,
                        'price_unit': -commission,
                        'amount_currency': sign * commission,
                        'display_type': 'cogs',
                    }))

            move = self.env['account.move'].create({
                'ref': self.name,
                'move_type': 'entry',
                'is_ygg_entry': True,
                'journal_id': self.journal_id.id,
                'inv_total': commission,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            # move.action_post() #manual posting
            if ygg_order:
                ygg_order.commission_entry_id = move.id

        self.write({
            'state': 'posted',
            'posted_before': True,
        })

    def action_invoice_print(self):
        invoice = self.env['account.move'].browse(self.env.context['active_ids'])
        legacy_orders = invoice.mapped('legacy_order_ids')
        discount = sum(legacy_orders.mapped('legacy_order_lines').mapped('discount_amount'))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Print Tax Invoice',
            'view_mode': 'form',
            'res_model': 'tax.invoice.wizard',
            'target': 'new',
            'context': {
                'default_inv_number': invoice.name,
                'default_inv_date': invoice.date,
                'default_due_date': invoice.invoice_date_due,
                'default_delivery_date': invoice.date,
                'default_payment_term_id': invoice.invoice_payment_term_id.id,
                'default_discount_type': 'amount',
                'default_discount_rate': discount,
                'default_move_ids': [(6, 0, invoice.ids)]
            }
        }


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    exchange_rate = fields.Float('Forex Rate', digits=(12, 6),
        compute='_compute_exchange_rate' )

    @api.depends('currency_id', 'company_currency_id')
    def _compute_exchange_rate(self):
        for record in self:
            if record.currency_id == record.company_currency_id:
                record.exchange_rate = 1
            else:
                record.exchange_rate = self.env["ygg.exchange.rate"].get_ygg_exchange_rate(
                    record.currency_id.id, record.company_currency_id.id
                )



    amount_currency = fields.Monetary(
        string='Amount in Local Currency',
        group_operator=None,
        compute='_compute_amount_currency', inverse='_inverse_amount_currency', store=True, readonly=False,
        precompute=True,
        help="The amount expressed in an optional other currency if it is a multi-currency entry.")

    @api.depends('currency_rate', 'balance')
    def _compute_amount_currency(self):
        for line in self:
            if line.amount_currency is False:
                line.amount_currency = line.currency_id.round(line.balance * line.currency_rate)
            if line.currency_id == line.company_id.currency_id:
                line.amount_currency = line.balance

    @api.onchange('amount_currency', 'currency_id')
    def _inverse_amount_currency(self):
        for line in self:
            if line.currency_id == line.company_id.currency_id and line.balance != line.amount_currency:
                line.balance = line.amount_currency
            elif (
                    line.currency_id != line.company_id.currency_id
                    and not line.move_id.is_invoice(True)
                    and not self.env.is_protected(self._fields['balance'], line)
            ):
                line.balance = line.company_id.currency_id.round(line.amount_currency / line.currency_rate)

    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Customer',
        compute='_compute_partner_id', inverse='_inverse_partner_id', store=True, readonly=False, precompute=True,
        ondelete='restrict',
    )

    converted_currency_id = fields.Many2one('res.currency', string="Currency")
    converted_amount = fields.Float('Unit Price(Local Currency)')
    is_multi_currency = fields.Boolean(compute='check_multi_currency')
    amount_in_base_currency = fields.Float('Amount in Base Currency', compute='_compute_amount_in_base_currency')
    base_residual_currency = fields.Float('Residual in Base Currency', compute='_compute_base_residual_currency', digits=(16, 3))
    bank_rate = fields.Float(
        digits=(12, 6),
        group_operator="avg",
        help="The currency of rate 1 to the rate of the currency.",
    )

    @api.depends('amount_residual_currency')
    def _compute_base_residual_currency(self):
        for rec in self:
            accounting_date = rec.move_id.date if rec.move_id.date else date.today()
            if rec.currency_id != self.env.company.currency_id:
                rec.base_residual_currency = rec.currency_id._convert(
                    rec.amount_residual_currency, self.env.company.currency_id,
                    self.env.company, accounting_date
                )
            else:
                rec.base_residual_currency = rec.amount_residual_currency

    @api.onchange('converted_currency_id')
    def onchange_converted_currency_id(self):
        for record in self:
            if record.move_id.move_type in ['out_invoice', 'out_refund',
                                            'out_receipt'] and record.move_id.forex_rate == 'sell_rate':
                currency_rates = record.converted_currency_id.with_context(sell_rate=True)._get_rates(record.company_id, record.move_id.date or fields.Date.context_today(record))
            elif record.move_id.move_type in ['out_invoice', 'out_refund', 'out_receipt'] and record.move_id.forex_rate == 'buy_rate':
                currency_rates = record.converted_currency_id.with_context(buy_rate=True)._get_rates(record.company_id, record.move_id.date or fields.Date.context_today(record))
            else:
                currency_rates = record.converted_currency_id._get_rates(record.company_id, record.move_id.date or fields.Date.context_today(record))


    @api.onchange('converted_currency_id', 'converted_amount', 'exchange_rate', 'quantity')
    def _compute_amount_in_base_currency(self):
        for record in self:
            if record.converted_currency_id.id != record.move_id.currency_id.id:
                if record.move_id.move_type in ['out_invoice', 'out_refund', 'out_receipt'] and record.move_id.forex_rate == 'sell_rate':
                    converted_amount = record.converted_currency_id.with_context(sell_rate=True)._convert(record.converted_amount, record.move_id.currency_id, self.env.company, date.today())
                elif record.move_id.move_type in ['out_invoice', 'out_refund', 'out_receipt'] and record.move_id.forex_rate == 'buy_rate':
                    converted_amount = record.converted_currency_id.with_context(buy_rate=True)._convert(record.converted_amount, record.move_id.currency_id, self.env.company, date.today())
                else:
                    converted_amount = record.converted_currency_id.with_context(line_forex_rate=record.exchange_rate, line_currency_id=record.converted_currency_id.id)._convert(record.converted_amount, record.move_id.currency_id, self.env.company, date.today())

                record.amount_in_base_currency = converted_amount
            else:
                record.amount_in_base_currency = record.converted_amount

    @api.onchange('converted_currency_id', 'amount_in_base_currency')
    def onchange_amount_in_base_currency(self):
        self.price_unit = self.amount_in_base_currency

    @api.depends('product_id', 'converted_currency_id', 'quantity')
    def check_multi_currency(self):
        for i in self:
            if i.currency_id:
                base_currency = i.currency_id.id
                if base_currency != i.converted_currency_id.id:
                    i.is_multi_currency = True
                else:
                    i.is_multi_currency = False
            else:
                i.is_multi_currency = False

    @api.constrains('account_id', 'display_type')
    def _check_payable_receivable(self):
        for line in self:
            account_type = line.account_id.account_type
            if line.move_id.partner_id.customer_type != 'pre_paid':
                if line.move_id.is_sale_document(include_receipts=True):
                    if (line.display_type == 'payment_term') ^ (account_type == 'asset_receivable'):
                        raise UserError(
                            _("Any journal item on a receivable account must have a due date and vice versa."))
            if line.move_id.is_purchase_document(include_receipts=True):
                if (line.display_type == 'payment_term') ^ (account_type == 'liability_payable'):
                    raise UserError(_("Any journal item on a payable account must have a due date and vice versa."))

    def _stock_account_get_anglo_saxon_price_unit(self):
        self.ensure_one()
        if not self.product_id:
            return self.price_unit
        price_unit = super(AccountMoveLine, self)._stock_account_get_anglo_saxon_price_unit()
        if self.product_id:
            price_unit = self.price_subtotal
        return price_unit


