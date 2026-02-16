from odoo import api, fields, models, _
from odoo.exceptions import UserError


class EcomGifts(models.Model):
    _name = "ecom.gifts"
    _description = "Split Swap"
    _rec_name = "product_id"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id DESC"

    db_name = fields.Char("Db Name")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    product_id = fields.Many2one("product.product", string="Brand")
    brand_id = fields.Integer("Brand ID")
    core_product = fields.Integer("Core Product ID")
    core_product_id = fields.Many2one("core.products", string="Core Product")
    corporate_id = fields.Many2one("res.partner", domain="[('customer_rank', '>', 0)]")
    currency_id = fields.Many2one("res.currency", string="Gift Currency")
    amount = fields.Monetary("Amount")
    base_amount = fields.Float("Base Amount")
    amount_in_aed = fields.Float("Amount in AED")
    applied_offer_amount = fields.Float("Applied Offer Amount")
    applied_offer_amount_in_aed = fields.Float("Applied Offer Amount in AED")
    code = fields.Char("Code")
    expiry_date = fields.Date("Expiry Date")
    is_offer_applied = fields.Boolean("Offer Applied")
    status = fields.Selection(
        [
            ("created", "Created"),
            ("sent", "Sent"),
            ("accepted", "Accepted"),
            ("utilised", "Utilised"),
            ("redeemed", "Redeemed"),
            ("paid", "Paid"),
            ("thanked", "Thanked"),
            ("cancelled", "Cancelled"),
            ("expired", "Expired"),
        ],
        default="sent",
    )
    legacy_gift_id = fields.Integer("Legacy Gift ID")
    legacy_parent_gift_id = fields.Integer("Legacy Parent Gift ID")
    sold_on = fields.Date("Sold On")
    redeemed_date = fields.Datetime("Redeemed Date")
    created_on = fields.Datetime("Created Date")
    spend_on = fields.Datetime("Split/Swap Date")
    commission_amount = fields.Float("Commission Revenue")
    line_reference = fields.Char("Line Reference")
    order_id = fields.Char(string="Order ID")
    ecom_order_id = fields.Many2one("ecom.order", string="Ecom Order")
    is_generic = fields.Boolean("Is Generic", related="product_id.is_generic")
    corporate_owner_entity = fields.Char(string="Corporate Owner Entity")
    before_split_swap_entity_id = fields.Many2one(
        "res.company",
        string="Retailer Entity Before Split/Swap",
        compute="_compute_after_split_swap_entity",
        stored=True,
    )
    after_split_swap_entity_id = fields.Many2one(
        string="Retailer Entity After Split/Swap",
        related="product_id.retailer_id.company_id",
    )
    commission_rate = fields.Char("Commission Rate")
    settlement_currency_id = fields.Many2one(
        related="product_id.retailer_id.base_currency_id"
    )
    exchange_rate = fields.Float(
        string="FX Rate",
        compute="_compute_settlement_amount",
    )
    amount_in_settlement_currency = fields.Monetary(
        string="Amount (Settlement Currency)",
        currency_field="settlement_currency_id",
        compute="_compute_settlement_amount",
    )
    is_intercompany = fields.Boolean(
        compute="_compute_is_intercompany", string="is_intercompany"
    )
    move_ids = fields.Many2many("account.move", string="Entry")
    invoice_status = fields.Selection(
        [
            ("unaccounted", "Unaccounted"),
            ("draft", "Draft"),
            ("accounted", "Accounted"),
            ("paid", "Paid"),
        ],
        string="Invoice Status",
        compute="_compute_order_status",
        search="_search_invoice_status",
        default="unaccounted",
    )

    @api.depends("move_ids", "move_ids.state", "move_ids.payment_state")
    def _compute_order_status(self):
        for record in self:
            move_ids = record.move_ids
            if not move_ids:
                record.invoice_status = "unaccounted"
            elif any(move.state == "draft" for move in move_ids):
                record.invoice_status = "draft"
            elif all(
                move.state == "posted" and move.payment_state != "paid"
                for move in move_ids
            ):
                record.invoice_status = "accounted"
            elif all(
                move.state == "posted" and move.payment_state == "paid"
                for move in move_ids
            ):
                record.invoice_status = "paid"
            else:
                record.invoice_status = "unaccounted"

    def _search_invoice_status(self, operator, value):
        """
        Custom search logic for the `invoice_status` field.
        """
        if operator != "=":
            raise NotImplementedError(
                _("Only equality operators are supported for invoice status.")
            )

        domain = []
        if value == "unaccounted":
            domain = [("move_ids", "=", False)]
        elif value == "draft":
            domain = [("move_ids.state", "in", ["draft"])]
        elif value == "accounted":
            domain = [
                ("move_ids.state", "=", "posted"),
                ("move_ids.payment_state", "!=", "paid"),
            ]
        elif value == "paid":
            domain = [
                ("move_ids.state", "=", "posted"),
                ("move_ids.payment_state", "=", "paid"),
            ]
        return domain

    @api.depends("before_split_swap_entity_id", "after_split_swap_entity_id")
    def _compute_is_intercompany(self):
        for each in self:
            each.is_intercompany = False
            if each.before_split_swap_entity_id != each.after_split_swap_entity_id:
                each.is_intercompany = True

    @api.depends("amount_in_settlement_currency")
    def _compute_settlement_amount(self):
        for record in self:
            fx_rate = self.env["ygg.exchange.rate"].get_ygg_exchange_rate(
                from_currency=record.currency_id.id,
                to_currency=record.settlement_currency_id.id,
            )
            record.amount_in_settlement_currency = record.amount * fx_rate
            record.exchange_rate = fx_rate

    @api.depends("after_split_swap_entity_id")
    def _compute_after_split_swap_entity(self):
        for record in self:
            child = self.env["ecom.spend.log.entry"].search(
                [("child_id", "=", record.id)]
            )
            record.before_split_swap_entity_id = False
            if child and child.root_id and child.root_id.after_split_swap_entity_id:
                record.before_split_swap_entity_id = (
                    child.root_id.after_split_swap_entity_id.id
                )

    def _validate_entities(self):
        """
        Validates the entities and returns a flag indicating whether
        the record is valid for further processing.
        """
        # Validate that both 'before' and 'after' entity IDs are set and not the same
        if (
            self.before_split_swap_entity_id
            and self.after_split_swap_entity_id
            and self.before_split_swap_entity_id == self.after_split_swap_entity_id
        ):
            return False

        # Check if intercompany mapping exists
        inter_company_id = self.env["intercompany.accounting"].search(
            [
                ("order_company_id", "=", self.before_split_swap_entity_id.id),
                ("secondary_company_id", "=", self.after_split_swap_entity_id.id),
            ],
            limit=1,
        )

        if not inter_company_id:
            raise UserError(
                _(
                    "Intercompany configuration is missing for these entities. Please set up the intercompany mapping."
                )
            )

        # Validate that mandatory account IDs are available
        mandatory_account_fields = {
            "payable_clearing_acc_id": "Payable Clearing Account"
        }

        # Validate accounts from the currency context for `before` and `after` entities
        for field, field_label in mandatory_account_fields.items():
            before_account = getattr(
                self.before_split_swap_entity_id.currency_id.with_company(
                    self.before_split_swap_entity_id
                ),
                field,
                None,
            )
            after_account = getattr(
                self.after_split_swap_entity_id.currency_id.with_company(
                    self.after_split_swap_entity_id
                ),
                field,
                None,
            )
            if not before_account or not after_account:
                raise UserError(_(f"{field_label} is missing for one of the entities."))

        # Validate that all necessary fields are set
        if (
            not self.amount
            or not self.currency_id
            or not self.before_split_swap_entity_id
            or not self.after_split_swap_entity_id
        ):
            raise UserError(
                _(
                    "Mandatory fields (Amount, Currency, Before/After Split Entities) are missing."
                )
            )

        # Check if a move entry already exists for this record
        if self.move_ids:
            raise UserError(
                _(
                    "An intercompany entry already exists for this record. Duplicate entries are not allowed."
                )
            )

        return True

    def _create_move_line(
        self, name, account_id, partner_id, debit, credit, currency_id, amount_currency
    ):
        """
        Creates a dictionary representing a single move line.
        """
        return {
            "name": name,
            "account_id": account_id,
            "partner_id": partner_id,
            "debit": round(debit, 2),
            "credit": round(credit, 2),
            "currency_id": currency_id,
            "amount_currency": round(amount_currency, 2),
        }

    def _prepare_move_lines(
        self, is_before, inter_company_id, amount_in_company_currency
    ):
        """
        Prepares the move lines based on whether it's for the 'before' or 'after' entity.
        """
        entity = (
            self.before_split_swap_entity_id
            if is_before
            else self.after_split_swap_entity_id
        )
        partner_id = entity.partner_id.id
        clearing_account_id = entity.currency_id.with_company(
            entity
        ).payable_clearing_acc_id.id

        if not inter_company_id:
            raise UserError(_("Intercompany account mapping is missing."))

        return [
            self._create_move_line(
                "Merchant Payable Clearing",
                clearing_account_id,
                partner_id,
                amount_in_company_currency if is_before else 0.0,
                0.0 if is_before else amount_in_company_currency,
                self.currency_id.id,
                self.amount if is_before else -self.amount,
            ),
            self._create_move_line(
                "Intercompany Transaction",
                (
                    inter_company_id.credit_account_id.id
                    if is_before
                    else inter_company_id.debit_account_id.id
                ),
                partner_id,
                0.0 if is_before else amount_in_company_currency,
                amount_in_company_currency if is_before else 0.0,
                self.currency_id.id,
                -self.amount if is_before else self.amount,
            ),
        ]

    def _create_account_moves(self, after_lines, before_lines, inter_company_id):
        """
        Creates account moves for the intercompany transactions.
        """
        account_move_obj = self.env["account.move"]
        return [
            account_move_obj.create(
                {
                    "move_type": "entry",
                    "is_ygg_entry": True,
                    "line_ids": [(0, 0, line) for line in after_lines],
                    "journal_id": inter_company_id.order_journal_id.id,
                    "partner_id": self.before_split_swap_entity_id.partner_id.id,
                    "ref": f"{self.ygg_record_id} [Inter-Company Entry]",
                }
            ).id,
            account_move_obj.create(
                {
                    "move_type": "entry",
                    "is_ygg_entry": True,
                    "line_ids": [(0, 0, line) for line in before_lines],
                    "journal_id": inter_company_id.secondary_journal_id.id,
                    "partner_id": self.after_split_swap_entity_id.partner_id.id,
                    "ref": f"{self.ygg_record_id} [Inter-Company Entry]",
                }
            ).id,
        ]

    def _create_entry(self):
        """
        Main method to create intercompany journal entries.
        """
        ygg_currency = self.env["ygg.exchange.rate"]

        # Compute amounts in respective currencies
        amount_in_before_currency = self.amount * ygg_currency.get_ygg_exchange_rate(
            self.currency_id.id, self.before_split_swap_entity_id.currency_id.id
        )
        amount_in_after_currency = self.amount * ygg_currency.get_ygg_exchange_rate(
            self.currency_id.id, self.after_split_swap_entity_id.currency_id.id
        )

        # Fetch intercompany mapping
        inter_company_id = self.env["intercompany.accounting"].search(
            [
                ("order_company_id", "=", self.before_split_swap_entity_id.id),
                ("secondary_company_id", "=", self.after_split_swap_entity_id.id),
            ],
            limit=1,
        )

        if not inter_company_id:
            raise UserError(
                _("Intercompany configuration is missing for these entities.")
            )

        # Prepare move lines
        after_lines = self._prepare_move_lines(
            True, inter_company_id, amount_in_before_currency
        )
        before_lines = self._prepare_move_lines(
            False, inter_company_id, amount_in_after_currency
        )

        # Create account moves and store their IDs
        move_ids = self._create_account_moves(
            after_lines, before_lines, inter_company_id
        )
        self.write({"move_ids": move_ids})

    def action_create_entry(self):
        """
        Public method to create intercompany entries after validation.
        Skips records where 'before' and 'after' entities are the same.
        Posts a log message when an entry is successfully created.
        """
        for record in self:
            if record._validate_entities():
                record._create_entry()
                # Post a message in the chatter/log
                record.message_post(
                    body=_("Intercompany entry has been successfully created."),
                    subtype_xmlid="mail.mt_note",  # Message type
                )
            else:
                # Optionally, post a log message for skipped records
                record.message_post(
                    body=_(
                        "This record was skipped as 'before' and 'after' entities are the same."
                    ),
                    subtype_xmlid="mail.mt_note",
                )

    def action_view_moves(self):
        """
        Opens the list view of the `move_ids` records.
        """
        self.ensure_one()
        if not self.move_ids:
            raise UserError(_("There are no moves associated with this record."))

        action = self.env.ref("kg_ygg_database.action_ygg_invoice_menu").read()[0]
        action["domain"] = [("id", "in", self.move_ids.ids)]
        return action

    def reset_entries(self):
        """
        Resets the move entries associated with this record.
        - Cancels all entries in move_ids.
        - Deletes the entries if they are not posted.
        - Raises an error if any entry is already posted and cannot be reset.
        """
        # Ensure there are move entries to reset
        if not self.move_ids:
            raise UserError(_("No move entries found to reset."))

        # Iterate through each move entry in move_ids
        for move in self.move_ids:
            # Check if the entry is already posted
            if move.state == "posted":
                raise UserError(
                    _("Posted entries cannot be reset. Entry ID: %s" % move.id)
                )

            # Cancel the move entry
            move.button_cancel()

            # Try to delete the move entry
            try:
                move.unlink()
                self.message_post(
                    body=_(
                        f"Successfully reset and deleted move entry with ID {move.id}."
                    ),
                    subtype_xmlid="mail.mt_note",
                )
            except Exception as e:
                raise UserError(
                    _("Error deleting move entry ID %s: %s" % (move.id, str(e)))
                )

        # Clear the move_ids field after resetting
        self.write({"move_ids": []})


class SpendLogEntry(models.Model):
    _name = "ecom.spend.log.entry"
    _rec_name = "child_id"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id DESC"

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    child_id = fields.Many2one("ecom.gifts", string="Child")
    parent_id = fields.Many2one("ecom.gifts", string="Parent")
    root_id = fields.Many2one("ecom.gifts", string="Root")
    ygg_created_date = fields.Datetime("Date Added")
    db_name = fields.Char("Db Name")

    reward_line_id = fields.Many2one(
        "orders.order.line", string="Rewards Line", compute="compute_line"
    )

    def compute_line(self):
        for rec in self:
            rec.reward_line_id = False
            if rec.root_id.core_product_id.code == "REW_LGCY":
                line = self.env["orders.order.line"].search(
                    [("ygg_record_id", "=", rec.root_id.ygg_record_id)], limit=1
                )
                rec.reward_line_id = line.id
