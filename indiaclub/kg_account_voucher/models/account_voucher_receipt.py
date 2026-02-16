from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class AccountVoucherReceipt(models.Model):
    _name = "account.voucher.receipt"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Account Voucher Receipt"
    _order = "date desc, id desc"
    _check_company_auto = True

    # def _get_default_journal(self):
    #     return self.env["account.journal"].search([("type", "in", ("bank", "cash"))], limit=1)

    name = fields.Char(string="Reference", size=64, readonly=True, default="/", copy=False)
    voucher_type = fields.Selection(
        [("receipt", "Receipt"), ("payment", "Payment")], default="receipt", string="Voucher Type", required=True
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Partner",
        ondelete="restrict",
        domain="['|', ('parent_id','=', False), ('is_company','=', True)]",
        tracking=True,
        check_company=True,
    )
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    prepared_by = fields.Many2one("res.users", string="Prepared By", default=lambda self: self.env.user.id)
    payee_name = fields.Char(string="Payee Name")
    state = fields.Selection([("draft", "Draft"), ("done", "Done"), ("cancelled", "Cancelled")], default="draft")
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company.id)
    journal_id = fields.Many2one(
        "account.journal",
        string="Journal",
        required=True,
        tracking=True,
        # domain="[('type', 'in', ('bank', 'cash'))]",
        # default=_get_default_journal,
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="Currency",
        compute="_compute_currency_id",
        store=True,
        readonly=False,
        precompute=True,
        help="The payment's currency.",
    )
    amount = fields.Float(
        string="Amount Paid", currency_field="currency_id", compute="_compute_amount", store=True
    )
    account_id = fields.Many2one(
        "account.account",
        string="Account",
        required=True,
        tracking=True,
        domain="[('account_type', '=', 'asset_cash')]",
    )
    bank_move_id = fields.Many2one("account.move", string="Bank Entry", copy=False)
    opening_balance = fields.Float(string="Opening Balance", currency_field="currency_id")
    closing_balance = fields.Float(string="Closing Balance", currency_field="currency_id")
    available_partner_bank_ids = fields.Many2one(
        comodel_name="res.partner.bank", readonly=False,
    )
    partner_bank_id = fields.Many2one(
        "res.partner.bank",
        string="Recipient Bank Account",
        readonly=False,
        store=True,
        tracking=True,
        compute="_compute_partner_bank_id",
        domain="[('id', 'in', available_partner_bank_ids)]",
        check_company=True,
    )
    invoice_balance = fields.Float()
    voucher_line_ids = fields.One2many("account.voucher.line", "voucher_id")
    voucher_move_id = fields.Many2one("account.move", string="Voucher Journal Entry", copy=False)
    invoice_line_ids = fields.One2many("voucher.invoice.line", "voucher_id")

    _sql_constraints = [
        (
            "check_amount_not_negative",
            "CHECK(amount >= 0.0)",
            "The payment amount cannot be negative.",
        ),
    ]

    @api.onchange("account_id")
    def onchange_account_id(self):
        if self.account_id:
            self.opening_balance = self.account_id.current_balance

    @api.depends("invoice_line_ids.paid_amount", "voucher_line_ids.amount")
    def _compute_amount(self):
        for rec in self:
            invoice_line_paid_amount = sum(rec.invoice_line_ids.mapped("paid_amount"))
            voucher_line_amount = sum(rec.voucher_line_ids.mapped("amount"))
            rec.amount = invoice_line_paid_amount + voucher_line_amount
            if rec.amount > (invoice_line_paid_amount + voucher_line_amount):
                raise UserError(_("Amount mismatch."))

    @api.onchange("amount")
    def onchange_amount(self):
        if self.amount:
            self.closing_balance = self.opening_balance + self.amount

    @api.depends("company_id", "journal_id", "voucher_type", "partner_id")
    @api.onchange("company_id", "journal_id", "voucher_type", "partner_id")
    def _onchange_available_partner_bank_ids(self):
        for pay in self:
            if pay.voucher_type == "receipt":
                pay.partner_bank_id = pay.journal_id.bank_account_id.id
            else:
                pay.partner_bank_id = pay.partner_id.bank_ids.filtered(
                    lambda x: x.company_id.id in (False, pay.company_id.id))._origin

    @api.depends("available_partner_bank_ids", "journal_id")
    def _compute_partner_bank_id(self):
        """The default partner_bank_id will be the first available on the partner."""
        for pay in self:
            pay.partner_bank_id = pay.available_partner_bank_ids[:1]._origin

    @api.onchange("journal_id")
    def onchange_journal_id(self):
        if self.journal_id:
            self.account_id = self.journal_id.default_account_id.id

    @api.depends("journal_id")
    def _compute_currency_id(self):
        for voucher in self:
            voucher.currency_id = voucher.journal_id.currency_id or voucher.journal_id.company_id.currency_id

    @api.model_create_multi
    def create(self, vals):
        self_comp = self.with_company(self.env.company.id)
        for val in vals:
            val["name"] = self_comp.env["ir.sequence"].next_by_code("account.voucher.receipt")
        return super().create(vals)

    def action_draft(self):
        self.write({"state": "draft"})

    def action_cancel(self):
        for voucher in self:
            if voucher.voucher_move_id:
                voucher.voucher_move_id.line_ids.remove_move_reconcile()
                voucher.voucher_move_id.button_draft()
                voucher.voucher_move_id.unlink()
            if voucher.bank_move_id:
                voucher.bank_move_id.line_ids.remove_move_reconcile()
                voucher.bank_move_id.button_draft()
                voucher.bank_move_id.unlink()
        self.write({"state": "cancelled"})

    def action_generate_bank_journal_entry(self):
        """
        Create a journal entry based on the voucher type.

        If the voucher type is `receipt` bank account will get debited and the partner's receivable account
        will get credited.

        if the voucher type is `payment` bank account will get credited and the partner's payable account
        will get debited.

        :return: account.move recordset
        """
        self.ensure_one()
        if self.voucher_type == "receipt":
            debit_account_id = self.journal_id.default_account_id.id
            credit_account_id = self.partner_id.property_account_receivable_id.id
        else:
            debit_account_id = self.partner_id.property_account_payable_id.id
            credit_account_id = self.journal_id.default_account_id.id
        move = self.env["account.move"].create(
            {
                "move_type": "entry",
                "journal_id": self.journal_id.id,
                "date": self.date,
                "ref": self.name,
                "voucher_id": self.id,
                "line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": self.name,
                            "account_id": debit_account_id,
                            "debit": self.amount,
                            "credit": 0.0,
                            "partner_id": self.partner_id.id,
                            "date_maturity": self.date,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "name": self.name,
                            "account_id": credit_account_id,
                            "debit": 0.0,
                            "credit": self.amount,
                            "partner_id": self.partner_id.id,
                            "date_maturity": self.date,
                        },
                    ),
                ],
            }
        )
        move.action_post()
        return move

    def action_generate_voucher_journal_entry(self):
        """
        Create a journal entry based on the voucher type.

        The journal entry will be created for the voucher lines.

        The account of the voucher lines will get credited and the partner's receivable account will get
        debited if the voucher type is `receipt`.

        The account of the voucher lines will get debited and the partner's payable account will get
        credited if the voucher type is `payment`.

        :return: account.move recordset
        """
        self.ensure_one()
        if self.voucher_type == "receipt":
            debit_account_id = self.partner_id.property_account_receivable_id.id
            move = self.env["account.move"].create(
                {
                    "move_type": "entry",
                    "journal_id": self.journal_id.id,
                    "date": self.date,
                    "ref": self.name,
                    "voucher_id": self.id,
                    "line_ids": [
                                    (
                                        0,
                                        0,
                                        {
                                            "name": self.name,
                                            "account_id": line.account_id.id,
                                            "credit": line.amount,
                                            "debit": 0.0,
                                            "partner_id": self.partner_id.id,
                                            "date_maturity": self.date,
                                        },
                                    )
                                    for line in self.voucher_line_ids
                                ]
                                + [
                                    (
                                        0,
                                        0,
                                        {
                                            "name": self.name,
                                            "account_id": debit_account_id,
                                            "credit": 0.0,
                                            "debit": sum(self.voucher_line_ids.mapped("amount")),
                                            "partner_id": self.partner_id.id,
                                            "date_maturity": self.date,
                                        },
                                    )
                                ],
                }
            )
        else:
            credit_account_id = self.partner_id.property_account_payable_id.id
            move = self.env["account.move"].create(
                {
                    "move_type": "entry",
                    "journal_id": self.journal_id.id,
                    "date": self.date,
                    "ref": self.name,
                    "voucher_id": self.id,
                    "line_ids": [
                                    (
                                        0,
                                        0,
                                        {
                                            "name": self.name,
                                            "account_id": line.account_id.id,
                                            "debit": line.amount,
                                            "credit": 0.0,
                                            "partner_id": self.partner_id.id,
                                            "date_maturity": self.date,
                                        },
                                    )
                                    for line in self.voucher_line_ids
                                ]
                                + [
                                    (
                                        0,
                                        0,
                                        {
                                            "name": self.name,
                                            "account_id": credit_account_id,
                                            "debit": 0.0,
                                            "credit": sum(self.voucher_line_ids.mapped("amount")),
                                            "partner_id": self.partner_id.id,
                                            "date_maturity": self.date,
                                        },
                                    )
                                ],
                }
            )
        move.action_post()
        return move

    def action_reconcile(self, bank_move_id, voucher_move_id):
        """
        Reconcile the bank move line, voucher move line and the invoice lines.

        :param bank_move_id: account.move recordset
        :param voucher_move_id: account.move recordset

        :return True
        """
        self.ensure_one()
        invoice_lines = self.invoice_line_ids.filtered_domain([("paid_amount", ">", 0.0)])
        invoice_lines.mapped("move_id")
        bank_reconcile_line_id = bank_move_id.line_ids.filtered_domain(
            [("account_id.account_type", "in", ("asset_receivable", "liability_payable"))]
        )
        if voucher_move_id:
            voucher_move_id.js_assign_outstanding_line(bank_reconcile_line_id.id)
        for each_invoice_line in invoice_lines:
            each_invoice_line.move_id.with_context(
                paid_amount=each_invoice_line.paid_amount, reconcile_move_id=each_invoice_line.move_id.id
            ).js_assign_outstanding_line(bank_reconcile_line_id.id)
        return True

    def action_confirm(self):
        bank_move_id = self.action_generate_bank_journal_entry()
        voucher_move_id = False
        if len(self.voucher_line_ids) > 0:
            voucher_move_id = self.action_generate_voucher_journal_entry()
        self.action_reconcile(bank_move_id, voucher_move_id)
        self.write(
            {
                "bank_move_id": bank_move_id.id,
                "voucher_move_id": voucher_move_id.id if voucher_move_id else False,
                "state": "done",
            }
        )

    def _get_due_invoice_lines(self):
        invoice_ids = self.env["account.move"].search(
            [
                ("partner_id", "=", self.partner_id.id),
                ("state", "=", "posted"),
                ("move_type", "=", "out_invoice"),
                ("payment_state", "!=", "paid"),
                ("amount_residual", ">", 0),
            ]
        )
        if not invoice_ids:
            raise ValidationError(_("There is no Invoices"))
        invoices = []
        for move in invoice_ids:
            invoices.append(
                {
                    "move_id": move.id,
                    "voucher_id": self.id,
                    "amount_residual": move.amount_residual,
                }
            )
        return invoices

    @api.onchange("partner_id")
    def onchange_partner_id(self):
        self.invoice_line_ids = False
        if self.partner_id:
            self.env["voucher.invoice.line"].create(self._get_due_invoice_lines())

    def unlink(self):
        for rec in self:
            if rec.state == "done":
                raise UserError(_("You cannot delete a receipt that is already posted."))
        return super(AccountVoucherReceipt, self).unlink()

    def button_open_bank_entry(self):
        self.ensure_one()
        return {
            "name": _("Bank Entry"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "context": {"create": False},
            "view_mode": "form",
            "res_id": self.bank_move_id.id,
        }

    def button_open_voucher_entry(self):
        self.ensure_one()
        return {
            "name": _("Voucher Entry"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "context": {"create": False},
            "view_mode": "form",
            "res_id": self.voucher_move_id.id,
        }


class VoucherInvoiceLine(models.Model):
    _name = "voucher.invoice.line"
    _description = "Voucher Invoice Line"

    voucher_id = fields.Many2one("account.voucher.receipt", string="Voucher")
    move_id = fields.Many2one("account.move", string="Account Move")
    name = fields.Char(related="move_id.name")
    invoice_date_due = fields.Date(related="move_id.invoice_date_due")
    date = fields.Date(related="move_id.date")
    company_currency_id = fields.Many2one(related="move_id.company_currency_id")
    amount_total = fields.Monetary(related="move_id.amount_total", currency_field="company_currency_id")
    amount_residual = fields.Monetary(currency_field="company_currency_id")
    paid_amount = fields.Monetary(string="Paid Amount", currency_field="company_currency_id")

    @api.constrains("paid_amount")
    def _check_paid_amount(self):
        for rec in self:
            if rec.paid_amount < 0:
                raise ValidationError(_("Paid Amount must be greater than 0."))
            elif rec.paid_amount > rec.amount_residual:
                raise ValidationError(_("Paid Amount must be less than or equal to Residual Amount."))


class AccountVoucherLine(models.Model):
    _name = "account.voucher.line"
    _description = "Account Voucher Lines"

    voucher_id = fields.Many2one("account.voucher.receipt", string="Voucher")
    name = fields.Char(string="Description", required=True)
    account_id = fields.Many2one("account.account", string="Account", required=True)
    analytic_account_id = fields.Many2one("account.analytic.account", string="Analytic Account")
    tax_ids = fields.Many2many("account.tax", string="Taxes")
    amount = fields.Float(string="Amount", required=True)

    @api.constrains("amount")
    def _check_amount(self):
        for rec in self:
            if rec.amount < 0:
                raise ValidationError(_("Amount must be greater than 0."))
