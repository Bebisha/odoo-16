from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class YGGPaymentRegister(models.TransientModel):
    _name = 'ygg.payment.register'
    _description = 'YGG Register Payment'

    payment_date = fields.Date(string="Payment Date", required=True,
                               default=fields.Date.context_today)
    entry_id = fields.Many2one('account.move', string="Journal Entry")
    entry_line_id = fields.Many2one('account.move.line', string="Journal Item")
    partner_id = fields.Many2one('res.partner', related="entry_line_id.partner_id", string="Partner", required=True)
    base_currency_id = fields.Many2one('res.currency', related="partner_id.base_currency_id", string="Base Currency",
                                       required=True)
    is_prepaid = fields.Boolean(default=False)
    journal_id = fields.Many2one(
        comodel_name='account.journal', readonly=False, precompute=True,
        domain="[('id', 'in', available_journal_ids)]")
    available_journal_ids = fields.Many2many(
        comodel_name='account.journal',
        compute='_compute_available_journal_ids'
    )

    company_id = fields.Many2one('res.company', store=True, copy=False, default=lambda self: self.env.company)

    amount = fields.Monetary('Amount', required=True, digits=(16, 3))
    com_amount = fields.Float('Com Amount', required=True, digits=(16, 3))
    source_amount = fields.Float('Amount', required=True, digits=(16, 3))
    source_currency_id = fields.Many2one('res.currency', string="Currency")
    currency_id = fields.Many2one('res.currency', string="Currency", readonly=True)

    balance_amount = fields.Monetary(string="Balance Amount", compute='compute_balance_amount', digits=(16, 3))
    payment_difference_handling = fields.Selection(
        string="Payment Difference Handling",
        selection=[('open', 'Keep open'), ('reconcile', 'Mark as fully paid')], default='open'
    )

    writeoff_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Difference Account",
        copy=False,
        domain="[('deprecated', '=', False)]",
        store=True,
        readonly=False,
    )
    writeoff_label = fields.Char(string='Journal Item Label', default='Write-Off',
                                 help='Change label of the counterpart that will hold the payment difference')
    account_type = fields.Selection([('payable', 'Payable'), ('receivable', 'Receivable')], default='receivable',
                                    string="Account Type")

    apply_manual_currency_rate = fields.Boolean('Manual Currency Rate', default=True)

    manual_currency_rate = fields.Float(
        digits=(12, 6),
        group_operator="avg",
        help="The currency of rate 1 to the rate of the currency.",
    )
    bank_rate = fields.Float(
        digits=(12, 6),
        group_operator="avg",
        help="The currency of rate 1 to the rate of the currency.",
    )
    is_company_currency = fields.Boolean()
    forex_rate = fields.Selection([('sell_rate', 'Sell Rate'), ('buy_rate', 'Buy Rate'),
                                   ('default_rate', 'Default Rate')], default='default_rate', string="Forex Rate", required=True)

    @api.onchange('currency_id')
    def onchange_currency(self):
        self.is_company_currency = False
        if self.env.company.currency_id == self.currency_id:
            self.is_company_currency = True
            self.bank_rate = self.base_currency_id.rate

    @api.onchange('bank_rate')
    def onchange_bank_rate(self):
        if self.env.company.currency_id == self.currency_id:
            self.manual_currency_rate = 1.0 / self.bank_rate

    @api.depends('forex_rate', 'currency_id')
    @api.onchange('forex_rate', 'currency_id')
    def onchange_forex_rate(self):
        if self.forex_rate == 'sell_rate':
            query = """SELECT r.sell_rate FROM res_currency_rate r
            WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.sell_rate != 0 ORDER BY r.name DESC LIMIT 1
            """
            self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            currency_rates = self._cr.dictfetchall()
            self.manual_currency_rate = currency_rates[0]['sell_rate']
        elif self.forex_rate == 'buy_rate':
            query = """SELECT r.buy_rate FROM res_currency_rate r
            WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.buy_rate != 0 ORDER BY r.name DESC LIMIT 1
            """
            self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            currency_rate = self._cr.dictfetchall()
            self.manual_currency_rate = currency_rate[0]['buy_rate']
        else:
            query = """SELECT r.rate FROM res_currency_rate r
            WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.rate != 0 ORDER BY r.name DESC LIMIT 1
            """
            self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            currency_rate = self._cr.dictfetchall()
            self.manual_currency_rate = currency_rate[0]['rate']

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

    # def _compute_company_rate(self):
    #     last_rate = self.env['res.currency.rate']._get_last_rates_for_companies(self.company_id | self.env.company)
    #     for rec in self:
    #         company = rec.company_id or self.env.company
    #         rec.manual_currency_rate = (rec.technical_rate or rec._get_latest_rate().rate or 1.0) / last_rate[company]

    # @api.onchange('manual_currency_rate')
    # def _inverse_company_rate(self):
    #     last_rate = self.env['res.currency.rate']._get_last_rates_for_companies(self.company_id | self.env.company)
    #     for rec in self:
    #         company = rec.company_id or self.env.company
    #         rec.technical_rate = rec.manual_currency_rate * last_rate[company]

    # currency_rate = fields.Float(compute="compute_currency_rate", string="Currency Rate", digits=(12, 6))
    #
    # @api.depends('currency_id')
    # def compute_currency_rate(self):
    #     self.currency_rate = self.env['res.currency']._get_conversion_rate(
    #         self.currency_id,
    #         self.env.company.currency_id,
    #         self.env.company, self.entry_id.date)

    @api.depends('amount', 'currency_id')
    @api.onchange('amount', 'currency_id')
    def compute_balance_amount(self):
        source_amount = self.source_currency_id._convert(
            self.source_amount, self.currency_id, self.env.company, self.entry_id.date)
        # source_amount = self.source_currency_id.with_context(manual_currency=self.manual_currency_rate,
        #                                                      register_currency=self.currency_id.id,
        #                                                      base_currency=self.base_currency_id.id)._convert(
        #     self.source_amount, self.currency_id, self.env.company, self.entry_id.date)
        self.balance_amount = -1 * (abs(source_amount) - abs(self.amount)) if self.account_type == 'payable' else (
                    abs(source_amount) - abs(self.amount))

    @api.depends('journal_id')
    @api.onchange('journal_id')
    def onchange_journal_id(self):
        if self.journal_id.currency_id and self.journal_id.currency_id != self.currency_id:
            self.currency_id = self.journal_id.currency_id.id
        else:
            self.currency_id = self.source_currency_id.id
        self.forex_rate = 'default_rate'

    @api.depends('currency_id', 'manual_currency_rate')
    @api.onchange('currency_id', 'manual_currency_rate')
    def onchange_currency_id(self):
        if self.source_currency_id == self.currency_id:
            source_amount = self.source_currency_id._convert(
            self.source_amount, self.env.company.currency_id, self.env.company, self.entry_id.date)
            if self.manual_currency_rate:
                amount = self.env.company.currency_id._convert(
                    source_amount, self.currency_id, self.env.company, self.entry_id.date)
                if self.manual_currency_rate != round(self.currency_id.rate, 6):
                    self.amount = source_amount * self.manual_currency_rate
                else:
                    self.amount = amount
            else:
                self.amount = self.source_amount
        elif self.env.company.currency_id == self.currency_id:
            self.amount = self.com_amount
            if self.currency_id != self.source_currency_id:
                self.amount = self.source_amount / self.bank_rate
        elif self.env.company.currency_id != self.currency_id:
            amount = self.env.company.currency_id.with_context(manual_currency=self.manual_currency_rate,
                                                   register_currency=self.currency_id.id,
                                                   base_currency=self.base_currency_id.id)._convert(
                self.com_amount, self.currency_id, self.env.company, self.entry_id.date)
            self.amount = amount
        elif self.source_currency_id != self.currency_id:
            amount = self.source_currency_id.with_context(manual_currency=self.manual_currency_rate,
                                                   register_currency=self.currency_id.id,
                                                   base_currency=self.base_currency_id.id)._convert(
                self.source_amount, self.currency_id, self.env.company, self.entry_id.date)
            self.amount = amount
        else:
            self.amount = self.amount

    @api.depends('available_journal_ids')
    def _compute_journal_id(self):
        for wizard in self:
            wizard.journal_id = self.env['account.journal'].search([
                ('type', 'in', ('bank', 'cash')),
                ('company_id', '=', wizard.company_id.id),
                ('id', 'in', self.available_journal_ids.ids)
            ], limit=1)

    @api.depends('company_id', 'currency_id')
    def _compute_available_journal_ids(self):
        for wizard in self:
            wizard.available_journal_ids = self.env['account.journal'].search([
                ('company_id', '=', wizard.company_id.id),
                ('type', 'in', ('bank', 'cash')),
            ])

    def action_create_payment(self):
        lines = []
        if self.currency_id.id != self.env.company.currency_id.id:
            bc_amount = self.currency_id._convert(abs(self.amount), self.env.company.currency_id, self.env.company,
                                                  self.payment_date)

            b_amount = self.currency_id._convert(abs(self.amount), self.base_currency_id, self.env.company,
                                                 self.payment_date)

            balance_amount = self.currency_id._convert(
                self.balance_amount, self.env.company.currency_id,
                self.env.company, self.payment_date)
            b_balance_amount = self.currency_id._convert(abs(self.balance_amount), self.base_currency_id, self.env.company,
                                                         self.payment_date)

            # if self.base_currency_id.id == self.env.company.currency_id.id:
            #     amount = bc_amount
            # if self.forex_rate == 'sell_rate':
            #     query = """SELECT r.sell_rate FROM res_currency_rate r
            #     WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.sell_rate != 0 ORDER BY r.name DESC LIMIT 1
            #     """
            #     self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            #     currency_rate = self._cr.dictfetchall()
            #     if round(currency_rate[0]['sell_rate'], 12) != self.manual_currency_rate:
            #         raise UserError(("You cannot create a payment with different exchange rate.\nAltering the forex rate has no effect on the journal entry because the company's currency matches the partner's base currency,which creates no exchange rate entry."))
            # elif self.forex_rate == 'buy_rate':
            #     query = """SELECT r.buy_rate FROM res_currency_rate r
            #     WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.buy_rate != 0 ORDER BY r.name DESC LIMIT 1
            #     """
            #     self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            #     currency_rate = self._cr.dictfetchall()
            #     if round(currency_rate[0]['buy_rate'], 12) != self.manual_currency_rate:
            #         raise UserError(("You cannot create a payment with different exchange rate.\nAltering the forex rate has no effect on the journal entry because the company's currency matches the partner's base currency,which creates no exchange rate entry."))
            # else:
            #     query = """SELECT r.rate FROM res_currency_rate r
            #     WHERE r.name <= %s AND r.company_id = %s AND r.currency_id = %s AND r.rate != 0 ORDER BY r.name DESC LIMIT 1
            #     """
            #     self._cr.execute(query, (self.payment_date, self.env.company.id, self.currency_id.id))
            #     currency_rate = self._cr.dictfetchall()
            #     if round(currency_rate[0]['rate'], 12) != self.manual_currency_rate:
            #         raise UserError(("You cannot create a payment with different exchange rate.\nAltering the forex rate has no effect on the journal entry because the company's currency matches the partner's base currency,which creates no exchange rate entry."))
            # else:
            if self.manual_currency_rate != round(self.currency_id.rate, 6):
                amount = self.currency_id.with_context(manual_currency=self.manual_currency_rate,
                                                       register_currency=self.currency_id.id,
                                                       base_currency=self.base_currency_id.id)._convert(abs(self.amount),
                                                                                                        self.env.company.currency_id,
                                                                                                        self.env.company,
                                                                                                        self.payment_date)
            else:
                amount = self.currency_id._convert(abs(self.amount), self.env.company.currency_id, self.env.company,
                                                   self.payment_date)

            line_amount = self.base_currency_id.with_context(manual_currency=self.manual_currency_rate,
                                                             register_currency=self.currency_id.id,
                                                             base_currency=self.base_currency_id.id)._convert(
                abs(self.entry_line_id.amount_residual_currency),
                self.env.company.currency_id,
                self.env.company,
                self.payment_date)

            # amount = self.source_currency_id._convert(abs(self.source_amount), self.env.company.currency_id, self.env.company,
            #                                    self.payment_date)
            if self.partner_id.get_currency_account(
                    'receivable') != self.partner_id.property_account_receivable_id.id or self.partner_id.get_currency_account(
                'payable') != self.partner_id.property_account_payable_id.id:
                raise UserError(_("Please check partner Receivable/Payable accounts!"))

            if self.entry_line_id.debit:
                if self.payment_difference_handling == 'reconcile':
                    if self.balance_amount and self.writeoff_account_id:
                        # balance_amount = self.currency_id.with_context(manual_currency=self.manual_currency_rate, register_currency=self.currency_id.id, base_currency=self.base_currency_id.id)._convert(abs(self.balance_amount), self.env.company.currency_id,
                        #                                            self.env.company, self.payment_date)
                        # b_balance_amount = self.currency_id._convert(abs(self.balance_amount), self.base_currency_id, self.env.company,
                        #                        self.payment_date)
                        lines.append((0, 0, {
                            'name': 'Bank',
                            'account_id': self.journal_id.default_account_id.id,
                            'partner_id': self.partner_id.id,
                            'debit': amount,
                            'credit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': abs(self.amount),
                        }))
                        lines.append((0, 0, {
                            'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                            'account_id': self.partner_id.get_currency_account(
                                'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                'payable'),
                            'partner_id': self.partner_id.id,
                            'debit': 0.00,
                            'credit': amount + balance_amount,
                            'currency_id': self.base_currency_id.id,
                            'amount_currency': -1 * (abs(b_amount) + abs(b_balance_amount)),
                        }))
                        lines.append((0, 0, {
                            'name': self.writeoff_label,
                            'account_id': self.writeoff_account_id.id,
                            'partner_id': self.partner_id.id,
                            'debit': abs(balance_amount),
                            'credit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': abs(self.balance_amount),
                        }))
                    else:
                        lines.append((0, 0, {
                            'name': 'Bank',
                            'account_id': self.journal_id.default_account_id.id,
                            'partner_id': self.partner_id.id,
                            'debit': amount - balance_amount,
                            'credit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': abs(self.amount),
                        }))
                        lines.append((0, 0, {
                            'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                            'account_id': self.partner_id.get_currency_account(
                                'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                'payable'),
                            'partner_id': self.partner_id.id,
                            'debit': 0.00,
                            'credit': amount - balance_amount,
                            'currency_id': self.base_currency_id.id,
                            # 'amount_currency': -abs(b_amount),
                            'amount_currency': -abs(self.entry_line_id.amount_residual_currency),
                        }))
                else:
                    lines.append((0, 0, {
                        'name': 'Bank',
                        'account_id': self.journal_id.default_account_id.id,
                        'partner_id': self.partner_id.id,
                        # 'debit': amount - balance_amount,
                        'debit': amount - balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
                    lines.append((0, 0, {
                        'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                        'account_id': self.partner_id.get_currency_account(
                            'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                            'payable'),
                        'partner_id': self.partner_id.id,
                        'amount_currency': -(
                            abs(self.entry_line_id.amount_residual_currency)) if self.base_currency_id.id != self.env.company.currency_id.id else (
                                    -1 * (amount - balance_amount)),
                        # 'amount_currency': -(abs(self.entry_line_id.amount_residual_currency)),
                        'debit': 0.00,
                        'credit': amount - balance_amount,
                        'currency_id': self.base_currency_id.id,
                        # 'amount_currency': -abs(b_amount),
                        # 'amount_currency': -(abs(self.entry_line_id.amount_currency)),

                    }))
                if self.entry_id.ygg_topup_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': amount - balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))
                elif self.entry_id.ygg_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': amount - balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))
                elif self.entry_id.gift_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': amount - balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

            else:

                if self.payment_difference_handling == 'reconcile':

                    if self.balance_amount and self.writeoff_account_id:
                        if self.entry_id.ygg_purchase_req_id:
                            if self.is_prepaid:
                                lines.append((0, 0, {
                                    'name': 'Account Payable',
                                    'account_id': self.partner_id.get_currency_account('payable'),
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount + balance_amount,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': abs(self.amount) + abs(self.balance_amount),
                                }))

                                p_commission_amount = self.currency_id.with_context(
                                    manual_currency=self.manual_currency_rate, register_currency=self.currency_id.id,
                                    base_currency=self.base_currency_id.id)._convert(
                                    self.entry_id.ygg_purchase_req_id.commission_amount, self.env.company.currency_id,
                                    self.env.company, self.payment_date)

                                lines.append((0, 0, {
                                    'name': 'Unrealized Commission',
                                    'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': -abs(self.entry_id.ygg_purchase_req_id.commission_amount),
                                }))

                                lines.append((0, 0, {
                                    'name': 'Bank',
                                    'account_id': self.journal_id.default_account_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': amount - p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': - (
                                                abs(self.amount) - self.entry_id.ygg_purchase_req_id.commission_amount),
                                }))
                            else:
                                lines.append((0, 0, {
                                    'name': 'Inventory Account Payable',
                                    'account_id': self.env.company.inventory_payable_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount + balance_amount,
                                    'currency_id': self.base_currency_id.id,
                                    'amount_currency': abs(b_amount) + abs(b_balance_amount),
                                }))

                                lines.append((0, 0, {
                                    'name': 'Bank',
                                    'account_id': self.journal_id.default_account_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': -abs(self.amount),
                                }))
                        else:
                            lines.append((0, 0, {
                                'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                                'account_id': self.partner_id.get_currency_account(
                                    'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                    'payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': abs(amount) + abs(balance_amount),
                                'currency_id': self.base_currency_id.id,
                                'amount_currency': abs(b_amount) + abs(b_balance_amount),
                            }))
                            if self.entry_id.ygg_merchant_topup_id:
                                lines.append((0, 0, {
                                    'name': 'Bank',
                                    'account_id': self.journal_id.default_account_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': abs(amount),
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': - (abs(self.amount)),
                                }))
                        lines.append((0, 0, {
                            'name': self.writeoff_label,
                            'account_id': self.writeoff_account_id.id,
                            'partner_id': self.partner_id.id,
                            'credit': abs(balance_amount),
                            'debit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': -abs(self.balance_amount),
                        }))
                    else:
                        if self.entry_id.ygg_purchase_req_id:
                            if self.is_prepaid:
                                lines.append((0, 0, {
                                    'name': 'Account Payable',
                                    'account_id': self.partner_id.get_currency_account('payable'),
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount,
                                    'currency_id': self.base_currency_id.id,
                                    'amount_currency': abs(b_amount),
                                }))
                                p_commission_amount = self.currency_id.with_context(
                                    manual_currency=self.manual_currency_rate, register_currency=self.currency_id.id,
                                    base_currency=self.base_currency_id.id)._convert(
                                    self.entry_id.ygg_purchase_req_id.commission_amount, self.env.company.currency_id,
                                    self.env.company, self.payment_date)
                                lines.append((0, 0, {
                                    'name': 'Unrealized Commission',
                                    'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': -abs(self.entry_id.ygg_purchase_req_id.commission_amount),
                                }))
                                lines.append((0, 0, {
                                    'name': 'Bank',
                                    'account_id': self.journal_id.default_account_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': amount - p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': -(
                                                abs(self.amount) - self.entry_id.ygg_purchase_req_id.commission_amount),
                                }))
                            else:
                                lines.append((0, 0, {
                                    'name': 'Inventory Account Payable',
                                    'account_id': self.env.company.inventory_payable_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount,
                                    'currency_id': self.base_currency_id.id,
                                    'amount_currency': abs(b_amount),
                                }))
                                lines.append((0, 0, {
                                    'name': 'Bank',
                                    'account_id': self.journal_id.default_account_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': amount,
                                    'debit': 0.00,
                                    'currency_id': self.currency_id.id,
                                    'amount_currency': -1 * abs(self.amount),
                                }))
                        else:
                            lines.append((0, 0, {
                                'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                                'account_id': self.partner_id.get_currency_account(
                                    'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                    'payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': amount - balance_amount,
                                # 'debit': line_amount,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': abs(b_amount),
                                'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                            }))
                            # if self.entry_id.ygg_merchant_topup_id:
                            lines.append((0, 0, {
                                'name': 'Bank',
                                'account_id': self.journal_id.default_account_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': amount - balance_amount,
                                'debit': 0.00,
                                'currency_id': self.currency_id.id,
                                'amount_currency': -1 * abs(self.amount),
                            }))
                else:
                    if self.entry_id.ygg_purchase_req_id:
                        if self.is_prepaid:
                            p_commission_amount = self.currency_id.with_context(manual_currency=self.manual_currency_rate,
                                                                                register_currency=self.currency_id.id,
                                                                                base_currency=self.base_currency_id.id)._convert(
                                self.entry_id.ygg_purchase_req_id.commission_amount, self.env.company.currency_id,
                                self.env.company, self.payment_date)
                            if self.entry_id.ygg_purchase_req_id.purchase_currency_id == self.base_currency_id:
                                b_commission_amount = abs(self.entry_id.ygg_purchase_req_id.commission_amount)
                            else:
                                b_commission_amount = self.entry_id.ygg_purchase_req_id.currency_id._convert(
                                    abs(self.entry_id.ygg_purchase_req_id.commission_amount), self.base_currency_id,
                                    self.env.company,
                                    self.payment_date)
                            if self.base_currency_id.id != self.env.company.currency_id.id:
                                lines.append((0, 0, {
                                    'name': 'Account Payable',
                                    'account_id': self.partner_id.get_currency_account('payable'),
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': abs(amount - balance_amount),
                                    'currency_id': self.base_currency_id.id,
                                    # 'amount_currency': abs(b_amount),
                                    'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                                }))
                                lines.append((0, 0, {
                                    'name': 'Unrealized Commission',
                                    'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.base_currency_id.id,
                                    'amount_currency': -1 * abs(self.entry_id.ygg_purchase_req_id.commission_amount),
                                }))
                            else:
                                lines.append((0, 0, {
                                    'name': 'Account Payable',
                                    'account_id': self.partner_id.get_currency_account('payable'),
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': abs(amount - balance_amount),
                                    'currency_id': self.base_currency_id.id,
                                    # 'amount_currency': abs(b_amount),
                                    # 'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                                }))
                                lines.append((0, 0, {
                                    'name': 'Unrealized Commission',
                                    'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': p_commission_amount,
                                    'debit': 0.00,
                                    'currency_id': self.base_currency_id.id,
                                    # 'amount_currency': -1 * b_commission_amount,
                                }))

                            lines.append((0, 0, {
                                'name': 'Bank',
                                'account_id': self.journal_id.default_account_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': abs(amount - balance_amount - p_commission_amount),
                                'debit': 0.00,
                                'currency_id': self.currency_id.id,
                                'amount_currency': -1 * (
                                    abs(self.amount - self.entry_id.ygg_purchase_req_id.commission_amount)),
                            }))
                        else:
                            if self.base_currency_id.id != self.env.company.currency_id.id:
                                lines.append((0, 0, {
                                    'name': 'Inventory Account Payable',
                                    'account_id': self.env.company.inventory_payable_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount - balance_amount,
                                    'currency_id': self.base_currency_id.id,
                                    # 'amount_currency': abs(b_amount),
                                    'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                                }))
                            else:
                                lines.append((0, 0, {
                                    'name': 'Inventory Account Payable',
                                    'account_id': self.env.company.inventory_payable_acc_id.id,
                                    'partner_id': self.partner_id.id,
                                    'credit': 0.00,
                                    'debit': amount - balance_amount,
                                    'currency_id': self.base_currency_id.id,
                                    # 'amount_currency': abs(b_amount),
                                    # 'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                                }))
                            lines.append((0, 0, {
                                'name': 'Bank',
                                'account_id': self.journal_id.default_account_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': amount - balance_amount,
                                'debit': 0.00,
                                'currency_id': self.currency_id.id,
                                'amount_currency': -abs(self.amount),
                            }))
                    else:
                        if self.base_currency_id.id != self.env.company.currency_id.id:
                            lines.append((0, 0, {
                                'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                                'account_id': self.partner_id.get_currency_account(
                                    'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                    'payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': amount + balance_amount,
                                # 'debit': line_amount,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': abs(b_amount),
                                'amount_currency': abs(
                                    self.entry_line_id.amount_residual_currency),
                            }))
                        else:
                            lines.append((0, 0, {
                                'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                                'account_id': self.partner_id.get_currency_account(
                                    'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                    'payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': amount + balance_amount,
                                # 'debit': line_amount,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': abs(b_amount),
                            }))
                        # if self.entry_id.ygg_merchant_topup_id:
                        lines.append((0, 0, {
                            'name': 'Bank',
                            'account_id': self.journal_id.default_account_id.id,
                            'partner_id': self.partner_id.id,
                            'credit': amount + balance_amount,
                            'debit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': -1 * abs(self.amount),
                        }))
                if self.entry_id.ygg_topup_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': amount - balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
                elif self.entry_id.ygg_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': amount - balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
                elif self.entry_id.gift_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': amount - balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': amount - balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
        else:
            b_amount = abs(self.amount) * self.bank_rate
            # base_amount = self.currency_id.with_context(manual_currency=self.bank_rate,
            #                                             base_currency=self.base_currency_id.id,
            #                                            company_currency=self.currency_id.id)._convert(abs(self.amount) ,
            #                                                                                             self.base_currency_id,
            #                                                                                             self.env.company ,
            #                                                                                             self.payment_date)
            c_balance_amount = abs(self.balance_amount)
            c_amount = abs(self.amount)

            if self.partner_id.get_currency_account(
                    'receivable') != self.partner_id.property_account_receivable_id.id or self.partner_id.get_currency_account(
                'payable') != self.partner_id.property_account_payable_id.id:
                raise UserError(_("Please check partner Receivable/Payable accounts!"))
            if self.entry_line_id.debit:
                lines.append((0, 0, {
                    'name': 'Bank',
                    'account_id': self.journal_id.default_account_id.id,
                    'partner_id': self.partner_id.id,
                    # 'debit': amount - balance_amount,
                    'debit': c_amount - c_balance_amount,
                    'credit': 0.00,
                    'currency_id': self.currency_id.id,
                    'amount_currency': c_amount - c_balance_amount,
                }))
                lines.append((0, 0, {
                    'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                    'account_id': self.partner_id.get_currency_account(
                        'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                        'payable'),
                    'partner_id': self.partner_id.id,
                    'amount_currency': -(c_amount - c_balance_amount),
                    # 'amount_currency': -(abs(self.entry_line_id.amount_residual_currency)),
                    'debit': 0.00,
                    'credit': c_amount - c_balance_amount,
                    'currency_id': self.base_currency_id.id,
                    # 'amount_currency': -abs(b_amount),
                    # 'amount_currency': -(abs(self.entry_line_id.amount_currency)),

                }))
                if self.entry_id.ygg_topup_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': c_amount - c_balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': c_amount,
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(c_amount),
                    }))
                elif self.entry_id.ygg_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': c_amount - c_balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(c_amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(c_amount),
                    }))
                elif self.entry_id.gift_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'debit': c_amount - c_balance_amount,
                        'credit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(c_amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'debit': 0.00,
                        'credit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(c_amount),
                    }))

            else:
                if self.entry_id.ygg_purchase_req_id:
                    if self.is_prepaid:
                        p_commission_amount = self.entry_id.ygg_purchase_req_id.commission_amount * self.bank_rate
                        # if self.entry_id.ygg_purchase_req_id.purchase_currency_id == self.base_currency_id:
                        #     b_commission_amount = abs(self.entry_id.ygg_purchase_req_id.commission_amount)
                        # else:
                        #     b_commission_amount = self.entry_id.ygg_purchase_req_id.currency_id._convert(
                        #         abs(self.entry_id.ygg_purchase_req_id.commission_amount), self.base_currency_id,
                        #         self.env.company,
                        #         self.payment_date)
                        if self.base_currency_id.id != self.env.company.currency_id.id:
                            lines.append((0, 0, {
                                'name': 'Account Payable',
                                'account_id': self.partner_id.get_currency_account('payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': abs(c_amount),
                                'currency_id': self.base_currency_id.id,
                                'bank_rate': self.bank_rate,
                                # 'amount_currency': abs(b_amount),
                                'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                            }))
                            lines.append((0, 0, {
                                'name': 'Unrealized Commission',
                                'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': p_commission_amount,
                                'debit': 0.00,
                                'bank_rate': self.bank_rate,
                                'currency_id': self.base_currency_id.id,
                                'amount_currency': -1 * abs(self.entry_id.ygg_purchase_req_id.commission_amount),
                            }))
                        else:
                            lines.append((0, 0, {
                                'name': 'Account Payable',
                                'account_id': self.partner_id.get_currency_account('payable'),
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': abs(c_amount),
                                'currency_id': self.base_currency_id.id,
                                'bank_rate': self.bank_rate,
                                'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                                # 'amount_currency': abs(b_amount),
                                # 'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                            }))
                            lines.append((0, 0, {
                                'name': 'Unrealized Commission',
                                'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': p_commission_amount,
                                'debit': 0.00,
                                'bank_rate': self.bank_rate,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': -1 * b_commission_amount,
                            }))

                        lines.append((0, 0, {
                            'name': 'Bank',
                            'account_id': self.journal_id.default_account_id.id,
                            'partner_id': self.partner_id.id,
                            'credit': abs(c_amount - p_commission_amount),
                            'debit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': -1 * (abs(c_amount - p_commission_amount)),
                        }))
                    else:
                        if self.base_currency_id.id != self.env.company.currency_id.id:
                            lines.append((0, 0, {
                                'name': 'Inventory Account Payable',
                                'account_id': self.env.company.inventory_payable_acc_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': c_amount - c_balance_amount,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': abs(b_amount),
                                'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                            }))
                        else:
                            lines.append((0, 0, {
                                'name': 'Inventory Account Payable',
                                'account_id': self.env.company.inventory_payable_acc_id.id,
                                'partner_id': self.partner_id.id,
                                'credit': 0.00,
                                'debit': c_amount - c_balance_amount,
                                'currency_id': self.base_currency_id.id,
                                # 'amount_currency': abs(b_amount),
                                # 'amount_currency': abs(self.entry_line_id.amount_residual_currency),
                            }))
                        lines.append((0, 0, {
                            'name': 'Bank',
                            'account_id': self.journal_id.default_account_id.id,
                            'partner_id': self.partner_id.id,
                            'credit': c_amount - c_balance_amount,
                            'debit': 0.00,
                            'currency_id': self.currency_id.id,
                            'amount_currency': -abs(c_amount - c_balance_amount),
                        }))
                else:
                    if self.base_currency_id.id != self.env.company.currency_id.id:
                        lines.append((0, 0, {
                            'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                            'account_id': self.partner_id.get_currency_account(
                                'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                'payable'),
                            'partner_id': self.partner_id.id,
                            'credit': 0.00,
                            'debit': c_amount - c_balance_amount,
                            # 'debit': line_amount,
                            'currency_id': self.base_currency_id.id,
                            'amount_currency': abs(b_amount),
                            'bank_rate': self.bank_rate,
                            # 'amount_currency': abs(
                            #     self.entry_line_id.amount_residual_currency),
                        }))
                    else:
                        lines.append((0, 0, {
                            'name': 'Account Receivable' if self.account_type == 'receivable' else 'Account Payable',
                            'account_id': self.partner_id.get_currency_account(
                                'receivable') if self.account_type == 'receivable' else self.partner_id.get_currency_account(
                                'payable'),
                            'partner_id': self.partner_id.id,
                            'credit': 0.00,
                            'debit': c_amount - c_balance_amount,
                            'bank_rate': self.bank_rate,
                            # 'debit': line_amount,
                            'currency_id': self.base_currency_id.id,
                            # 'amount_currency': abs(b_amount),
                        }))
                    # if self.entry_id.ygg_merchant_topup_id:
                    lines.append((0, 0, {
                        'name': 'Bank',
                        'account_id': self.journal_id.default_account_id.id,
                        'partner_id': self.partner_id.id,
                        'credit': c_amount - c_balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -1 * abs(c_amount),
                    }))
                if self.entry_id.ygg_topup_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': c_amount - c_balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
                elif self.entry_id.ygg_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': c_amount - c_balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
                elif self.entry_id.gift_payment_id and self.partner_id.customer_type == 'pre_paid' and self.partner_id.inv_on_topup:
                    lines.append((0, 0, {
                        'name': "Deferred AR",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('deferred'),
                        'credit': c_amount - c_balance_amount,
                        'debit': 0.00,
                        'currency_id': self.currency_id.id,
                        'amount_currency': -abs(self.amount),
                    }))

                    lines.append((0, 0, {
                        'name': "Advance Amount",
                        'partner_id': self.partner_id.id,
                        'account_id': self.partner_id.get_currency_account('advance'),
                        'credit': 0.00,
                        'debit': c_amount - c_balance_amount,
                        'currency_id': self.currency_id.id,
                        'amount_currency': abs(self.amount),
                    }))
        move = self.env['account.move'].create({
            'move_type': 'entry',
            'ref': 'Register Payment' if not self.entry_id.ygg_purchase_req_id else 'Payment to merchant/retailer for inventory stocks',
            'journal_id': self.journal_id.id,
            'partner_id': self.entry_line_id.partner_id.id,
            'apply_manual_currency_rate': True,
            'manual_currency_rate': self.manual_currency_rate,
            'date': self.payment_date,
            'line_ids': lines
        })
        move.action_post()

        if self.account_type == 'receivable':
            lines = (move.line_ids + self.entry_line_id).filtered(
                lambda
                    line: line.account_id.id == self.partner_id.get_currency_account(
                    'receivable') and not line.reconciled)
        else:
            if self.entry_id.ygg_purchase_req_id:
                if self.is_prepaid:
                    lines = (move.line_ids + self.entry_id.line_ids).filtered(
                        lambda
                            line: line.account_id.id == self.partner_id.get_currency_account(
                            'payable') and not line.reconciled)
                else:
                    lines = (move.line_ids + self.entry_id.line_ids).filtered(
                        lambda
                            line: line.account_id.id == self.env.company.inventory_payable_acc_id.id and not line.reconciled)
            else:
                lines = (move.line_ids + self.entry_id.line_ids).filtered(
                    lambda line: line.account_id.id == self.partner_id.get_currency_account(
                        'payable') and not line.reconciled)
        lines.reconcile()

        if self.base_currency_id.id == self.env.company.currency_id.id:
            residual_line = self.entry_line_id.filtered(
                lambda line: line.base_residual_currency and not line.reconciled)
            amount_residual = residual_line.base_residual_currency

            company = self.company_id
            if not company:
                return
            journal = company.currency_exchange_journal_id
            if amount_residual > 0.0:
                exchange_account = company.expense_currency_exchange_account_id
            else:
                exchange_account = company.income_currency_exchange_account_id
            if residual_line:
                move_lines = [(0, 0, {
                    'name': _('Currency exchange rate difference'),
                    'debit': -amount_residual if amount_residual < 0.0 else 0.0,
                    'credit': amount_residual if amount_residual > 0.0 else 0.0,
                    'amount_currency': -amount_residual,
                    'account_id': residual_line.account_id.id,
                    'currency_id': residual_line.currency_id.id,
                    'partner_id': residual_line.partner_id.id,
                    'sequence': 1,
                }),
                              (0, 0, {
                                  'name': _('Currency exchange rate difference'),
                                  'debit': amount_residual if amount_residual > 0.0 else 0.0,
                                  'credit': -amount_residual if amount_residual < 0.0 else 0.0,
                                  'amount_currency': amount_residual,
                                  'account_id': exchange_account.id,
                                  'currency_id': residual_line.currency_id.id,
                                  'partner_id': residual_line.partner_id.id,
                                  'sequence': 2,
                              }),
                              ]
                exchange_move = self.env['account.move'].create({
                    'move_type': 'entry',
                    'ref': 'Currency exchange rate difference',
                    'journal_id': journal.id,
                    'date': self.payment_date,
                    'line_ids': move_lines
                })
                exchange_move.action_post()

                if self.account_type == 'receivable':
                    lines = (exchange_move.line_ids + self.entry_line_id).filtered(
                        lambda line: line.account_id.id == self.partner_id.get_currency_account(
                            'receivable') and not line.reconciled)
                else:
                    lines = (exchange_move.line_ids + self.entry_id.line_ids).filtered(
                        lambda line: line.account_id.id == self.partner_id.get_currency_account(
                            'payable') and not line.reconciled)
                lines.reconcile()
            else:
                if self.account_type == 'receivable':
                    residual_line = move.line_ids.filtered(
                        lambda line: line.account_id.id == self.partner_id.get_currency_account(
                            'receivable') and line.base_residual_currency and not line.reconciled)
                else:
                    residual_line = move.line_ids.filtered(
                        lambda line: line.account_id.id == self.partner_id.get_currency_account(
                            'payable') and line.base_residual_currency and not line.reconciled)
                amount_residual = residual_line.base_residual_currency

                if amount_residual > 0.0:
                    exchange_account = company.expense_currency_exchange_account_id
                else:
                    exchange_account = company.income_currency_exchange_account_id
                if residual_line:
                    move_lines = [(0, 0, {
                        'name': _('Currency exchange rate difference'),
                        'debit': -amount_residual if amount_residual < 0.0 else 0.0,
                        'credit': amount_residual if amount_residual > 0.0 else 0.0,
                        'amount_currency': -amount_residual,
                        'account_id': residual_line.account_id.id,
                        'currency_id': residual_line.currency_id.id,
                        'partner_id': residual_line.partner_id.id,
                        'sequence': 1,
                    }),
                                  (0, 0, {
                                      'name': _('Currency exchange rate difference'),
                                      'debit': amount_residual if amount_residual > 0.0 else 0.0,
                                      'credit': -amount_residual if amount_residual < 0.0 else 0.0,
                                      'amount_currency': amount_residual,
                                      'account_id': exchange_account.id,
                                      'currency_id': residual_line.currency_id.id,
                                      'partner_id': residual_line.partner_id.id,
                                      'sequence': 2,
                                  }),
                                  ]
                    exchange_move = self.env['account.move'].create({
                        'move_type': 'entry',
                        'ref': 'Currency exchange rate difference',
                        'journal_id': journal.id,
                        'date': self.payment_date,
                        'line_ids': move_lines
                    })
                    exchange_move.action_post()

                    if self.account_type == 'receivable':
                        lines = (exchange_move.line_ids + move.line_ids).filtered(
                            lambda line: line.account_id.id == self.partner_id.get_currency_account(
                                'receivable') and not line.reconciled)
                    else:
                        lines = (exchange_move.line_ids + move.line_ids).filtered(
                            lambda line: line.account_id.id == self.partner_id.get_currency_account(
                                'payable') and not line.reconciled)
                    lines.reconcile()

