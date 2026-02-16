# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class CashDeposit(models.Model):
    _name = "cash.deposit"
    _description = "Cash Deposit/Order"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    name = fields.Char(string="Reference", readonly=True, default="/", copy=False)
    order_date = fields.Date(default=fields.Date.context_today, readonly=True,
                             states={"draft": [("readonly", "=", False)]}, )
    date = fields.Date(states={"done": [("readonly", "=", True)]}, tracking=True, copy=False,
                       help="Used as date for the journal entry.", required=True)
    currency_id = fields.Many2one("res.currency", required=True, tracking=True, readonly=True,
                                  states={"draft": [("readonly", "=", False)]}, )
    state = fields.Selection(
        [("draft", "Draft"), ("confirm", "Confirmed"), ('handover', 'Handed over'), ("done", "Deposit")],
        string="Status",
        default="draft",
        readonly=True, tracking=True, )
    operation_type = fields.Selection([("deposit", "Cash Deposit"), ('handover', 'Handover')], default='deposit',
                                      required=True, readonly=True)
    move_id = fields.Many2one("account.move", string="Journal Entry", readonly=True, check_company=True)
    company_id = fields.Many2one("res.company", required=True, readonly=True,
                                 states={"draft": [("readonly", "=", False)]}, tracking=True,
                                 default=lambda self: self.env.company)
    total_amount = fields.Monetary(compute="_compute_total_amount", precompute=True, store=True,
                                   currency_field="currency_id", tracking=True)
    bank_journal_id = fields.Many2one("account.journal", string="Bank Journal",
                                      domain="[('company_id', '=', company_id), ('type', '=', 'bank'), ('bank_account_id', '!=', False)]",
                                      check_company=True, readonly=True, states={"draft": [("readonly", "=", False)],
                                                                                 "handover": [
                                                                                     ("readonly", "=", False)]},
                                      tracking=True, )
    cash_journal_id = fields.Many2one("account.journal", string="Cash Journal", required=True,
                                      domain="[('company_id', '=', company_id), ('type', '=', 'cash')]",
                                      check_company=True, readonly=True, states={"draft": [("readonly", "=", False)]},
                                      tracking=True, )
    handover_journal_id = fields.Many2one("account.journal", string="Handover Journal",
                                          check_company=True, readonly=True,
                                          domain="[('company_id', '=', company_id), ('type', '=', 'cash')]",
                                          states={"draft": [("readonly", "=", False)]},
                                          tracking=True, )
    line_ids = fields.One2many("cash.deposit.line", "deposit_id", string="Lines", readonly=True,
                               states={"draft": [("readonly", "=", False)]}, )
    is_reconcile = fields.Boolean(
        compute="_compute_is_reconcile", store=True, string="Reconciled"
    )
    is_deposit = fields.Boolean(
        store=True, string="To Deposit"
    )
    # is_deposit = fields.Boolean('To Deposit',default=False)
    notes = fields.Text("Notes")
    move_ids = fields.One2many("account.move", 'cash_deposit_id', string="Journal Entry", readonly=True,
                               check_company=True,
                               ondelete='cascade')
    entry_count = fields.Integer(compute='compute_count')

    _sql_constraints = [
        (
            "name_company_unique",
            "unique(company_id, name)",
            "A cash deposit with this reference already exists in this company.",
        ),

    ]

    def get_journal_entry(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entry',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': "{'create': False}"
        }

    def compute_count(self):
        for record in self:
            record.entry_count = len(self.move_ids)

    @api.onchange('operation_type')
    def onchange_deposit(self):
        self.is_deposit = False
        if self.operation_type == 'deposit':
            self.is_deposit = True

    @api.constrains("cash_journal_id", "currency_id")
    def _check_deposit(self):
        for rec in self:
            if rec.currency_id and rec.cash_journal_id:
                if (
                        rec.cash_journal_id.currency_id
                        and rec.currency_id != rec.cash_journal_id.currency_id
                ) or (
                        not rec.cash_journal_id.currency_id
                        and rec.currency_id != rec.company_id.currency_id
                ):
                    raise ValidationError(
                        _(
                            "On {deposit}, the cash journal {cash_journal} is not "
                            "in the selected currency {currency}."
                        ).format(
                            deposit=rec.display_name,
                            cash_journal=rec.cash_journal_id.display_name,
                            currency=rec.currency_id.name,
                        )
                    )

    @api.depends("line_ids.subtotal")
    def _compute_total_amount(self):
        for rec in self:
            total_amount = 0
            for line in rec.line_ids:
                total_amount += line.subtotal
            rec.total_amount = total_amount

    @api.depends("move_ids.line_ids.reconciled", "company_id")
    def _compute_is_reconcile(self):
        for rec in self:
            reconcile = False
            if rec.move_ids:
                for move in rec.move_ids:
                    for line in move.line_ids:

                        if (
                                line.account_id.id != rec.cash_journal_id.default_account_id.id
                                and line.reconciled
                        ):
                            reconcile = True
            rec.is_reconcile = reconcile

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        journals = self.env["account.journal"]
        company = self.env.company
        currency = company.currency_id
        # pre-set cash_journal_id and bank_journal_id if there is only one
        domain = [("company_id", "=", company.id)]
        cash_journals = journals.search(
            domain
            + [
                ("type", "=", "cash"),
                "|",
                ("currency_id", "=", False),
                ("currency_id", "=", currency.id),
            ]
        )
        if len(cash_journals) == 1:
            res["cash_journal_id"] = cash_journals.id
        bank_journals = journals.search(
            domain + [("type", "=", "bank"), ("bank_account_id", "!=", False)]
        )
        if len(bank_journals) == 1:
            res["bank_journal_id"] = bank_journals.id
        res.update(
            {
                "company_id": company.id,
                "currency_id": currency.id,
            }
        )
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "company_id" in vals:
                self = self.with_company(vals["company_id"])
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "account.cash.deposit"
                )
        return super().create(vals_list)

    def reset_to_draft(self):
        for rec in self:
            if rec.move_ids:
                for move_id in rec.move_ids:
                    if rec.is_reconcile:
                        raise UserError(
                            _("%s has already been credited/debited on the bank account.")
                            % rec.display_name
                        )
                    move = move_id
                    if move.state == "posted":
                        move.button_draft()
                    move.with_context(force_delete=True).unlink()
                    # self.move_ids = False
            rec.write({"state": "draft"})

    def unlink(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(
                    _("The %s is not in draft state, so you cannot delete it.")
                    % rec.display_name
                )
        return super().unlink()

    def confirm_order(self):
        self.ensure_one()
        self.line_ids.filtered(lambda x: x.qty == 0).unlink()
        # if self.operation_type:
        #     self.is_deposit = False
        self.write({"state": "confirm"})

    def _prepare_account_move(self, vals):
        self.ensure_one()
        date = vals.get("date") or self.date
        op_type = self.operation_type
        total_amount_comp_cur = self.currency_id._convert(
            self.total_amount, self.company_id.currency_id, self.company_id, date
        )
        if not self.company_id.transfer_account_id:
            raise UserError(_("The Inter-Banks Transfer Account is not configured."))
        bank_account_id = self.company_id.transfer_account_id.id

        cash_debit = cash_credit = bank_debit = bank_credit = 0.0
        if op_type == "deposit":
            cash_credit = total_amount_comp_cur
            bank_debit = total_amount_comp_cur

        # Cash move line
        cash_vals = {
            "account_id": self.cash_journal_id.default_account_id.id,
            "partner_id": False,
            "debit": cash_debit,
            "credit": cash_credit,
            "currency_id": self.currency_id.id,
            "amount_currency": self.total_amount * (op_type == "deposit" and -1 or 1),
        }
        # Bank move line
        bank_vals = {
            "account_id": bank_account_id,
            "partner_id": False,
            "debit": bank_debit,
            "credit": bank_credit,
            "currency_id": self.currency_id.id,
            "amount_currency": self.total_amount * (op_type == "deposit" and 1 or -1),
        }
        move_vals = {
            "journal_id": self.cash_journal_id.id,
            "date": date,
            "ref": self.display_name,
            "company_id": self.company_id.id,
            "line_ids": [(0, 0, cash_vals), (0, 0, bank_vals)],
        }
        return move_vals

    def _prepare_handover_from_cash(self):
        self.ensure_one()
        date = self.date
        total_amount_comp_cur = self.currency_id._convert(
            self.total_amount, self.company_id.currency_id, self.company_id, date
        )

        handover_move_from_cash_vals = {
            "journal_id": self.cash_journal_id.id,
            "date": date,
            "ref": f"Handover from Cash to {self.handover_journal_id.name} - ({self.display_name})",
            "company_id": self.company_id.id,
            "line_ids": [
                (0, 0, {
                    "account_id": self.cash_journal_id.default_account_id.id,
                    "partner_id": False,
                    "debit": 0,
                    "credit": total_amount_comp_cur,
                    "currency_id": self.currency_id.id,
                    "amount_currency": -self.total_amount,
                }),
                (0, 0, {
                    "account_id": self.handover_journal_id.default_account_id.id,
                    "partner_id": False,
                    "debit": total_amount_comp_cur,
                    "credit": 0,
                    "currency_id": self.currency_id.id,
                    "amount_currency": self.total_amount,  # Make this negative
                }),
            ],
        }
        return handover_move_from_cash_vals

    def _prepare_handover_to_bank(self):
        self.ensure_one()
        date = self.date
        total_amount_comp_cur = self.currency_id._convert(
            self.total_amount, self.company_id.currency_id, self.company_id, date
        )

        handover_move_to_bank_vals = {
            "journal_id": self.handover_journal_id.id,
            "date": date,
            "ref": f"Handover from {self.handover_journal_id.name} to Bank - ({self.display_name})",
            "company_id": self.company_id.id,
            "line_ids": [
                (0, 0, {
                    "account_id": self.handover_journal_id.default_account_id.id,
                    "partner_id": False,
                    "debit": 0,
                    "credit": total_amount_comp_cur,
                    "currency_id": self.currency_id.id,
                    "amount_currency": -self.total_amount,
                }),
                (0, 0, {
                    "account_id": self.company_id.transfer_account_id.id,
                    "partner_id": False,
                    "debit": total_amount_comp_cur,
                    "credit": 0,
                    "currency_id": self.currency_id.id,
                    "amount_currency": self.total_amount,  # Make this negative
                })
            ],
        }
        return handover_move_to_bank_vals

    def _prepare_validate(self, force_date=None):
        vals = {"state": "done"}
        if force_date:
            vals["date"] = force_date
        elif not self.date:
            vals["date"] = fields.Date.context_today(self)
        return vals

    def validate(self, force_date=None):
        self.ensure_one()
        self.line_ids.filtered(lambda x: x.qty == 0).unlink()
        if not self.line_ids:
            raise UserError(_("There are no non-zero lines on %s!") % self.display_name)
        vals = self._prepare_validate(force_date=force_date)
        if self.operation_type == 'deposit':
            move_vals = self._prepare_account_move(vals)
            move = self.env["account.move"].create(move_vals)
            move.action_post()
            # vals["move_id"] = move.id
            self.write({
                'move_ids': [(4, move.id)]
            })
        self.write(vals)

    def handover_validate(self):
        self.ensure_one()
        self.line_ids.filtered(lambda x: x.qty == 0).unlink()
        if not self.line_ids:
            raise UserError(_("There are no non-zero lines on %s!") % self.display_name)

        # vals = self._prepare_validate(force_date=force_date)
        if self.operation_type == 'handover':
            # Create and post handover move from cash to handover journal
            handover_move_from_cash_vals = self._prepare_handover_from_cash()
            handover_move_from_cash = self.env["account.move"].create(handover_move_from_cash_vals)
            handover_move_from_cash.action_post()

            # Create and post handover move from handover journal to bank
            handover_move_to_bank_vals = self._prepare_handover_to_bank()
            handover_move_to_bank = self.env["account.move"].create(handover_move_to_bank_vals)
            handover_move_to_bank.action_post()

            self.write({
                'move_ids': [(4, handover_move_from_cash.id), (4, handover_move_to_bank.id)]
            })
        if not self.is_deposit:
            self.is_deposit = True
        self.state = 'handover'


class CashDepositLine(models.Model):
    _name = "cash.deposit.line"
    _description = "Cash Deposit Lines"
    _order = "name"

    deposit_id = fields.Many2one("cash.deposit", ondelete="cascade")
    qty = fields.Integer(string="Quantity", default=1)
    amount = fields.Monetary("Amount", required=True, )
    name = fields.Char(string="Description", required=True, copy=False)
    subtotal = fields.Monetary(compute="_compute_subtotal", store=True, precompute=True)
    currency_id = fields.Many2one(related="deposit_id.currency_id", store=True)

    _sql_constraints = [
        ("qty_positive", "CHECK(qty >= 0)", "The quantity must be positive or null."),
    ]

    @api.depends("qty", "amount")
    def _compute_subtotal(self):
        for line in self:
            subtotal = 0
            if line:
                subtotal = line.amount * line.qty
            line.subtotal = subtotal
