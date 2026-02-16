from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    is_topup = fields.Boolean("Is Topup", copy=False)
    is_ygg_payment = fields.Boolean("Is YGG Payment", copy=False)
    ygg_topup_id = fields.Many2one('ygg.topup', copy=False)
    ygg_payment_id = fields.Many2one('ygg.payment.table', copy=False)
    gift_payment_id = fields.Many2one('gift.shop.corporate.corporatepayment', copy=False)
    has_invoice = fields.Boolean("Has Invoice")
    service_fee_vat = fields.Float("Service Fee Vat")
    topup_type = fields.Selection([('cash', 'Cash'), ('bank', 'Bank')])
    customer_type = fields.Selection([
        ('pre_paid', 'Pre Paid'),
        ('post_paid', 'Post Paid'),
        ('special', 'Special')
    ], 'Customer Type')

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

    @api.onchange('apply_manual_currency_rate', 'currency_id')
    def check_currency_id(self):
        if self.apply_manual_currency_rate and self.company_id:
            if self.currency_id == self.company_id.currency_id:
                self.apply_manual_currency_rate = False
                raise UserError(
                    _('Company currency and invoice currency same, You can not add manual Exchange rate for same currency.'))

            self.manual_currency_rate = self.currency_id.rate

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

    def action_post(self):
        res = super(AccountPayment, self).action_post()
        if self.ygg_topup_id:
            self.move_id.write({'ygg_topup_id': self.ygg_topup_id.id})
        # Legacy payment
        if self.ygg_payment_id:
            self.move_id.write({'ygg_payment_id': self.ygg_payment_id.id})

        if self.gift_payment_id:
            self.move_id.write({'gift_payment_id': self.gift_payment_id.id})
        return res

    def _get_valid_liquidity_accounts(self):
        result = super()._get_valid_liquidity_accounts()
        if self.customer_type == 'special':
            return result
        elif self.is_topup:
            return result + (self.env.company.advance_account_id,)
        elif self.is_ygg_payment: # Legacy payment
            return result + (self.env.company.legacy_advance_account_id,)
        else:
            return result

    def _prepare_move_line_default_vals(self, write_off_line_vals=None):
        res = super()._prepare_move_line_default_vals(write_off_line_vals = write_off_line_vals)
        if self.is_topup:
            if self.partner_id.topup_account_id:
                topup_account_id = self.partner_id.topup_account_id.id
            else:
                topup_account_id = self.env.company.topup_account_id.id
            charge_list = []
            amount = self.amount
            vz_bank_charge = self.vz_bank_charge
            vat_amount = self.service_fee_vat
            if self.env.company.currency_id.id != self.currency_id.id:
                if self.apply_manual_currency_rate:
                    amount = self.currency_id.with_context(manual_currency=self.manual_currency_rate)._convert(
                        amount, self.env.company.currency_id, self.env.company, self.date or date.today())
                    vz_bank_charge = self.currency_id.with_context(manual_currency=self.manual_currency_rate)._convert(
                        vz_bank_charge, self.env.company.currency_id, self.env.company, self.date or date.today())
                    vat_amount = self.currency_id.with_context(manual_currency=self.manual_currency_rate)._convert(
                        vat_amount, self.env.company.currency_id, self.env.company, self.date or date.today())
                else:
                    amount = self.currency_id._convert(
                        self.amount, self.env.company.currency_id, self.env.company, self.date or date.today())
                    vz_bank_charge = self.currency_id._convert(
                        self.vz_bank_charge, self.env.company.currency_id, self.env.company, self.date or date.today())
                    vat_amount = self.currency_id._convert(
                        vat_amount, self.env.company.currency_id, self.env.company, self.date or date.today())

            if self.service_fee_vat:
                credit = {
                    'name': "Service Fee Vat",
                    'date_maturity': self.date,
                    'amount_currency': -1 * vat_amount,
                    'currency_id': self.currency_id.id,
                    'debit': 0,
                    'credit': vat_amount,
                    'partner_id': self.partner_id.id,
                    'account_id': self.partner_id.get_currency_account('vat_output'),

                },
                charge_list.extend(credit)

            product = self.env.company.topup_product_id
            if not self.partner_id.get_currency_account('advance'):
                raise UserError("No advance account in corporate base currency!")
            if self.customer_type != 'special':
                credit = {
                    'name': "Advance Amount",
                    'date_maturity': self.date,
                    'amount_currency': -1 * (amount),
                    'currency_id': self.currency_id.id,
                    'debit': 0,
                    'credit': amount - vz_bank_charge - vat_amount,
                    'partner_id': self.partner_id.id,
                    'account_id': self.partner_id.get_currency_account('advance'),

                },
                charge_list.extend(credit)

            if self.has_invoice and self.customer_type != 'special':
                debit = {
                    'name': product.name,
                    'product_id': product.id,
                    'date_maturity': self.date,
                    'amount_currency': amount + vz_bank_charge + vat_amount,
                    'currency_id': self.currency_id.id,
                    'debit': amount,
                    'credit': 0,
                    'partner_id': self.partner_id.id,
                    'account_id': product.property_account_income_id.id if product.property_account_income_id else product.categ_id.property_account_income_categ_id.id,

                },

                charge_list.extend(debit)

            if not self.has_invoice and self.customer_type == 'pre_paid':
                for i in range(len(res)):
                    if res[i]['account_id'] == self.destination_account_id.id:
                        del res[i]
                        break

            charge_list.extend(res)
            res = charge_list
            if self.partner_id.customer_type == 'pre_paid':
                for d in res:
                    if d['account_id'] == self.outstanding_account_id.id:
                        d['account_id'] = topup_account_id
                        if d['debit']:
                            d['debit'] = amount + vz_bank_charge + vat_amount
                            d['amount_currency'] = amount + vz_bank_charge + vat_amount
                            d['currency_id'] = self.currency_id.id
                        elif d['credit']:
                            d['credit'] = amount + vz_bank_charge + vat_amount
                            d['amount_currency'] = amount + vz_bank_charge + vat_amount
                            d['currency_id'] = self.currency_id.id
            if self.env.company.currency_id.id != self.currency_id.id:
                for d in res:
                    if d['account_id'] == self.outstanding_account_id.id:
                        d['account_id'] = topup_account_id
                    if d['debit']:
                        d['debit'] = amount + vz_bank_charge + vat_amount
                        d['amount_currency'] = amount + vz_bank_charge + vat_amount
                    elif d['credit']:
                        d['credit'] = amount + vz_bank_charge + vat_amount
                        d['amount_currency'] = -1 * (amount + vz_bank_charge + vat_amount)
        elif self.is_ygg_payment: # Legacy payment
            payment_account_id = self.journal_id.default_account_id.id
            charge_list = []
            amount = self.amount
            if self.env.company.currency_id.id != self.currency_id.id:
                amount = self.currency_id._convert(
                    self.amount, self.env.company.currency_id, self.env.company, date.today())

            if not self.partner_id.get_currency_account('advance'):
                raise UserError("No advance account in corporate base currency!")
            if self.customer_type != 'special':
                credit = {
                    'name': "Advance Amount",
                    'date_maturity': self.date,
                    'amount_currency': -1 * amount,
                    'currency_id': self.currency_id.id,
                    'debit': 0,
                    'credit': amount,
                    'partner_id': self.partner_id.id,
                    'account_id': self.partner_id.get_currency_account('advance'),

                },
                charge_list.extend(credit)

            if self.has_invoice and self.customer_type != 'special':
                debit = {
                    'name': 'Deferred AR',
                    'date_maturity': self.date,
                    'amount_currency': amount,
                    'currency_id': self.currency_id.id,
                    'debit': amount,
                    'credit': 0,
                    'partner_id': self.partner_id.id,
                    'account_id': self.partner_id.get_currency_account('deferred'),

                },

                charge_list.extend(debit)

            if not self.has_invoice and self.customer_type == 'pre_paid':
                for i in range(len(res)):
                    if res[i]['account_id'] == self.destination_account_id.id:
                        del res[i]
                        break

            charge_list.extend(res)
            res = charge_list
            if self.customer_type == 'pre_paid':
                for d in res:
                    if d['account_id'] == self.outstanding_account_id.id:
                        d['account_id'] = payment_account_id
                        if d['debit']:
                            d['debit'] = amount
                            d['amount_currency'] = amount
                            d['currency_id'] = self.currency_id.id
                        elif d['credit']:
                            d['credit'] = amount
                            d['amount_currency'] = amount
                            d['currency_id'] = self.currency_id.id
            if self.env.company.currency_id.id != self.currency_id.id:
                for d in res:
                    if d['account_id'] == self.outstanding_account_id.id:
                        d['account_id'] = payment_account_id
                    if d['debit']:
                        d['debit'] = amount
                        d['amount_currency'] = amount
                    elif d['credit']:
                        d['credit'] = amount
                        d['amount_currency'] = -1 * amount
        return res
