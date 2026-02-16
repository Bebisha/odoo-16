from odoo import api, fields, models, _
import logging

logger = logging.getLogger(__name__)


class YggCurrency(models.Model):
    _name = "ygg.currency"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "YGG Currency"

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database name")
    currency_id = fields.Many2one(
        "res.currency", string="Odoo Currency", compute="_compute_currency"
    )
    name = fields.Char("Name", required=True)
    iso_code = fields.Char("ISO Code", required=True)
    decimal_notation = fields.Integer("Decimal Notation")

    @api.depends("iso_code")
    @api.onchange("iso_code")
    def _compute_currency(self):
        for rec in self:
            if rec.iso_code:
                currency = (
                    self.env["res.currency"]
                    .sudo()
                    .search([("name", "=", rec.iso_code)], limit=1)
                )
                rec.currency_id = currency.id
            else:
                rec.currency_id = False


class ResCurrency(models.Model):
    _inherit = "res.currency"

    sell_rate_ids = fields.One2many("res.currency.rate", "currency_id", string="Rates")
    payable_clearing_acc_id = fields.Many2one(
        "account.account",
        string="Payable Clearing Account",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    advance_account_id = fields.Many2one(
        "account.account",
        string="Advance Account(Customer)",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    supp_advance_account_id = fields.Many2one(
        "account.account",
        string="Advance Account(Supplier)",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    unrealised_comm_acc_id = fields.Many2one(
        "account.account",
        string="Unrealised Commission Account",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    deferred_receivable_acc_id = fields.Many2one(
        "account.account",
        string="Deferred Receivable Account",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    account_receivable_id = fields.Many2one(
        "account.account",
        string="Account Receivable",
        company_dependent=True,
        domain="[('account_type', '=', 'asset_receivable'), ('deprecated', '=', False), ('company_id', '=', current_company_id), ('currency_id', '=', id)]",
        help="This account will be used instead of the default one as the receivable account for the current partner",
    )
    account_payable_id = fields.Many2one(
        "account.account",
        string="Account Payable",
        company_dependent=True,
        domain="[('account_type', '=', 'liability_payable'), ('deprecated', '=', False), ('company_id', '=', current_company_id), ('currency_id', '=', id)]",
        help="This account will be used instead of the default one as the payable account for the current partner",
    )

    discount_account_id = fields.Many2one(
        "account.account", string="Discount Account", company_dependent=True
    )
    taxable_account_id = fields.Many2one(
        "account.account", string="Taxable Account", company_dependent=True
    )
    nontaxable_account_id = fields.Many2one(
        "account.account", string="Non-Taxable Account", company_dependent=True
    )
    vat_input_acc_id = fields.Many2one(
        "account.account",
        "Vat Input",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )
    vat_output_acc_id = fields.Many2one(
        "account.account",
        "Vat Output",
        company_dependent=True,
        domain="[('currency_id', '=', id), ('company_id', '=', current_company_id)]",
    )

    @api.model
    def _get_conversion_rate(self, from_currency, to_currency, company, date):
        if self.env.context.get("manual_currency"):
            currency_rates = (
                (from_currency + to_currency)
                .with_context(
                    change=self.env.context.get("change"),
                    line_curr=self.env.context.get("line_curr"),
                    manual_currency=self.env.context.get("manual_currency"),
                    from_cur=to_currency.id,
                    register_currency=self.env.context.get("register_currency"),
                    base_currency=self.env.context.get("base_currency"),
                )
                ._get_rates(company, date)
            )
        elif (
            self.env.context.get("sell_rate")
            or self.env.context.get("default_move_type") == "out_invoice"
        ):
            currency_rates = (
                (from_currency + to_currency)
                .with_context(sell_rate=True)
                ._get_rates(company, date)
            )
        elif (
            self.env.context.get("buy_rate")
            or self.env.context.get("default_move_type") == "in_invoice"
            or self.env.context.get("topup")
        ):
            currency_rates = (
                (from_currency + to_currency)
                .with_context(buy_rate=True)
                ._get_rates(company, date)
            )
        elif self.env.context.get("line_forex_rate"):
            currency_rates = (
                (from_currency + to_currency)
                .with_context(
                    line_forex_rate=self.env.context.get("line_forex_rate"),
                    line_currency_id=self.env.context.get("line_currency_id"),
                )
                ._get_rates(company, date)
            )
        else:
            currency_rates = (from_currency + to_currency)._get_rates(company, date)
        res = currency_rates.get(to_currency.id) / currency_rates.get(from_currency.id)
        if self.env.context.get("move_forex"):
            res = float(self.env.context.get("move_forex"))
        return res

    def _get_rates(self, company, date):
        if not self.ids:
            return {}

        if self.env.context.get("manual_currency") and self.env.context.get(
            "active_model"
        ) in ["account.move", "account.move.line"]:
            self.env["res.currency.rate"].flush_model(
                ["rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,COALESCE((SELECT r.rate FROM res_currency_rate r
                                                          WHERE r.currency_id = c.id AND r.name <= %s
                                                            AND (r.company_id IS NULL OR r.company_id = %s)
                                                       ORDER BY r.company_id, r.name DESC
                                                          LIMIT 1), 1.0) AS rate
                                           FROM res_currency c
                                           WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
            if (
                self.env.context.get("register_currency")
                and currency_rates.get(self.env.context.get("register_currency"))
                and not self.env.context.get("change")
            ):
                currency_rates[self.env.context.get("register_currency")] = (
                    self.env.context.get("manual_currency")
                )

        elif self.env.context.get("active_model") == "account.move":
            move = self.env["account.move"].browse(
                int(self.env.context.get("active_id"))
            )
            if move.apply_manual_currency_rate:
                self.env["res.currency.rate"].flush_model(
                    ["sell_rate", "currency_id", "company_id", "name"]
                )
                query = """SELECT c.id, COALESCE((SELECT r.rate FROM res_currency_rate r
                                                          WHERE r.currency_id = c.id AND r.name <= %s
                                                            AND (r.company_id IS NULL OR r.company_id = %s)
                                                       ORDER BY r.company_id, r.name DESC
                                                          LIMIT 1), 1.0) AS rate
                                           FROM res_currency c
                                           WHERE c.id IN %s"""
                self._cr.execute(query, (date, company.id, tuple(self.ids)))
                currency_rates = dict(self._cr.fetchall())
            elif move.move_type in ["in_invoice", "in_refund", "in_receipt"]:
                self.env["res.currency.rate"].flush_model(
                    ["sell_rate", "currency_id", "company_id", "name"]
                )
                query = """SELECT c.id,
                                  COALESCE((SELECT r.rate FROM res_currency_rate r
                                          WHERE r.currency_id = c.id AND r.name <= %s
                                            AND (r.company_id IS NULL OR r.company_id = %s)
                                       ORDER BY r.company_id, r.name DESC
                                          LIMIT 1), 1.0) AS rate
                           FROM res_currency c
                           WHERE c.id IN %s"""
                self._cr.execute(query, (date, company.id, tuple(self.ids)))
                currency_rates = dict(self._cr.fetchall())

            elif (
                move.move_type in ["out_invoice", "out_refund", "out_receipt"]
                and move.forex_rate == "sell_rate"
            ):
                self.env["res.currency.rate"].flush_model(
                    ["rate", "currency_id", "company_id", "name"]
                )
                query = """SELECT c.id,
                                  COALESCE((SELECT r.rate FROM res_currency_rate r
                                          WHERE r.currency_id = c.id AND r.name <= %s
                                            AND (r.company_id IS NULL OR r.company_id = %s)
                                       ORDER BY r.company_id, r.name DESC
                                          LIMIT 1), 1.0) AS rate
                           FROM res_currency c
                           WHERE c.id IN %s"""
                self._cr.execute(query, (date, company.id, tuple(self.ids)))
                currency_rates = dict(self._cr.fetchall())
            elif (
                move.move_type in ["out_invoice", "out_refund", "out_receipt"]
                and move.forex_rate == "buy_rate"
            ):
                self.env["res.currency.rate"].flush_model(
                    ["buy_rate", "currency_id", "company_id", "name"]
                )
                query = """SELECT c.id,
                                  COALESCE((SELECT r.buy_rate FROM res_currency_rate r
                                          WHERE r.currency_id = c.id AND r.name <= %s
                                            AND (r.company_id IS NULL OR r.company_id = %s)
                                       ORDER BY r.company_id, r.name DESC
                                          LIMIT 1), 1.0) AS rate
                           FROM res_currency c
                           WHERE c.id IN %s"""
                self._cr.execute(query, (date, company.id, tuple(self.ids)))
                currency_rates = dict(self._cr.fetchall())
            else:
                self.env["res.currency.rate"].flush_model(
                    ["rate", "currency_id", "company_id", "name"]
                )
                query = """SELECT c.id,
                                          COALESCE((SELECT r.rate FROM res_currency_rate r
                                                  WHERE r.currency_id = c.id AND r.name <= %s
                                                    AND (r.company_id IS NULL OR r.company_id = %s)
                                               ORDER BY r.company_id, r.name DESC
                                                  LIMIT 1), 1.0) AS rate
                                   FROM res_currency c
                                   WHERE c.id IN %s"""
                self._cr.execute(query, (date, company.id, tuple(self.ids)))
                currency_rates = dict(self._cr.fetchall())
        elif (
            self.env.context.get("sell_rate")
            and self.env.context.get("default_move_type")
            in ["out_invoice", "out_refund", "out_receipt"]
            or self.env.context.get("topup")
        ):
            self.env["res.currency.rate"].flush_model(
                ["sell_rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                              COALESCE((SELECT r.sell_rate FROM res_currency_rate r
                                      WHERE r.currency_id = c.id AND r.name <= %s
                                        AND (r.company_id IS NULL OR r.company_id = %s)
                                   ORDER BY r.company_id, r.name DESC
                                      LIMIT 1), 1.0) AS rate
                       FROM res_currency c
                       WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())

        elif self.env.context.get("buy_rate") and self.env.context.get(
            "default_move_type"
        ) in ["out_invoice", "out_refund", "out_receipt"]:
            self.env["res.currency.rate"].flush_model(
                ["buy_rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                              COALESCE((SELECT r.buy_rate FROM res_currency_rate r
                                      WHERE r.currency_id = c.id AND r.name <= %s
                                        AND (r.company_id IS NULL OR r.company_id = %s)
                                   ORDER BY r.company_id, r.name DESC
                                      LIMIT 1), 1.0) AS rate
                       FROM res_currency c
                       WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
        elif self.env.context.get("default_move_type") in [
            "in_invoice",
            "in_refund",
            "in_receipt",
        ]:
            self.env["res.currency.rate"].flush_model(
                ["rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                              COALESCE((SELECT r.rate FROM res_currency_rate r
                                      WHERE r.currency_id = c.id AND r.name <= %s
                                        AND (r.company_id IS NULL OR r.company_id = %s)
                                   ORDER BY r.company_id, r.name DESC
                                      LIMIT 1), 1.0) AS rate
                       FROM res_currency c
                       WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
        elif self.env.context.get("sell_rate"):
            self.env["res.currency.rate"].flush_model(
                ["sell_rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                              COALESCE((SELECT r.sell_rate FROM res_currency_rate r
                                      WHERE r.currency_id = c.id AND r.name <= %s
                                        AND (r.company_id IS NULL OR r.company_id = %s)
                                   ORDER BY r.company_id, r.name DESC
                                      LIMIT 1), 1.0) AS rate
                       FROM res_currency c
                       WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
        elif self.env.context.get("buy_rate"):
            self.env["res.currency.rate"].flush_model(
                ["buy_rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                              COALESCE((SELECT r.buy_rate FROM res_currency_rate r
                                      WHERE r.currency_id = c.id AND r.name <= %s
                                        AND (r.company_id IS NULL OR r.company_id = %s)
                                   ORDER BY r.company_id, r.name DESC
                                      LIMIT 1), 1.0) AS rate
                       FROM res_currency c
                       WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
        else:
            self.env["res.currency.rate"].flush_model(
                ["rate", "currency_id", "company_id", "name"]
            )
            query = """SELECT c.id,
                                      COALESCE((SELECT r.rate FROM res_currency_rate r
                                              WHERE r.currency_id = c.id AND r.name <= %s
                                                AND (r.company_id IS NULL OR r.company_id = %s)
                                           ORDER BY r.company_id, r.name DESC
                                              LIMIT 1), 1.0) AS rate
                               FROM res_currency c
                               WHERE c.id IN %s"""
            self._cr.execute(query, (date, company.id, tuple(self.ids)))
            currency_rates = dict(self._cr.fetchall())
        logger.info("currency_rates : %s" % currency_rates)
        if self.env.context.get("line_forex_rate"):
            currency_id = self.env.context.get("line_currency_id")
            if self.env.context.get("line_currency_id"):
                currency_rates[currency_id] = self.env.context.get("line_forex_rate")
        return currency_rates


class ResCurrencyRate(models.Model):
    _inherit = "res.currency.rate"

    buy_rate = fields.Float(
        string="Technical Buy Rate",
        digits=0,
    )

    unit_per_buy_rate = fields.Float(
        compute="_compute_unit_per_buy_rate",
        inverse="_inverse_unit_per_buy_rate",
        group_operator="avg",
        digits=0,
        string="Buy Rate(Unit Per)",
    )

    per_unit_buy_rate = fields.Float(
        compute="_compute_inverse_unit_per_buy_rate",
        inverse="_inverse_inverse_unit_per_buy_rate",
        group_operator="avg",
        digits=0,
        string="Buy Rate(Per Unit)",
    )

    sell_rate = fields.Float(
        string="Technical Sell Rate",
        digits=0,
    )
    unit_per_sell_rate = fields.Float(
        compute="_compute_unit_per_sell_rate",
        inverse="_inverse_unit_per_sell_rate",
        group_operator="avg",
        digits=0,
        string="Sell Rate(Unit Per)",
    )

    per_unit_sell_rate = fields.Float(
        compute="_compute_inverse_unit_per_sell_rate",
        inverse="_inverse_inverse_unit_per_sell_rate",
        group_operator="avg",
        digits=0,
        string="Sell Rate(Per Unit)",
    )

    @api.depends(
        "buy_rate", "name", "currency_id", "company_id", "currency_id.rate_ids.buy_rate"
    )
    @api.depends_context("company")
    def _compute_unit_per_buy_rate(self):
        last_rate = self.env["res.currency.rate"]._get_last_rates_for_companies(
            self.company_id | self.env.company
        )
        for rec in self:
            company = rec.company_id or self.env.company
            rec.unit_per_buy_rate = (
                rec.buy_rate or rec._get_latest_rate().rate or 1.0
            ) / last_rate[company]

    @api.onchange("unit_per_buy_rate")
    def _inverse_unit_per_buy_rate(self):
        last_rate = self.env["res.currency.rate"]._get_last_rates_for_companies(
            self.company_id | self.env.company
        )
        for rec in self:
            company = rec.company_id or self.env.company
            rec.buy_rate = rec.unit_per_buy_rate * last_rate[company]

    @api.depends("unit_per_buy_rate")
    def _compute_inverse_unit_per_buy_rate(self):
        for rec in self:
            rec.per_unit_buy_rate = 1.0 / rec.unit_per_buy_rate

    @api.onchange("per_unit_buy_rate")
    def _inverse_inverse_unit_per_buy_rate(self):
        for rec in self:
            rec.unit_per_buy_rate = 1.0 / rec.per_unit_buy_rate

    @api.depends(
        "sell_rate",
        "name",
        "currency_id",
        "company_id",
        "currency_id.rate_ids.sell_rate",
    )
    @api.depends_context("company")
    def _compute_unit_per_sell_rate(self):
        last_rate = self.env["res.currency.rate"]._get_last_rates_for_companies(
            self.company_id | self.env.company
        )
        for rec in self:
            company = rec.company_id or self.env.company
            rec.unit_per_sell_rate = (
                rec.sell_rate or rec._get_latest_rate().rate or 1.0
            ) / last_rate[company]

    @api.onchange("unit_per_sell_rate")
    def _inverse_unit_per_sell_rate(self):
        last_rate = self.env["res.currency.rate"]._get_last_rates_for_companies(
            self.company_id | self.env.company
        )
        for rec in self:
            company = rec.company_id or self.env.company
            rec.sell_rate = rec.unit_per_sell_rate * last_rate[company]

    @api.depends("unit_per_sell_rate")
    def _compute_inverse_unit_per_sell_rate(self):
        for rec in self:
            rec.per_unit_sell_rate = 1.0 / rec.unit_per_sell_rate

    @api.onchange("per_unit_sell_rate")
    def _inverse_inverse_unit_per_sell_rate(self):
        for rec in self:
            rec.unit_per_sell_rate = 1.0 / rec.per_unit_sell_rate
