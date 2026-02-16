import json
from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from ..services.core.utils import convert_to_user_timezone


class YggLegacyOrder(models.Model):
    _name = "ygg.legacy.order"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "YGG Legacy Orders"
    _order = "id desc"

    name = fields.Char("Name", default="New", required=True, readonly=True)
    ygg_record_id = fields.Integer("Order ID", copy=False, index="btree_not_null")
    db_name = fields.Char("Database name")
    total_amount = fields.Monetary("Total Amount", currency_field="currency_id")
    discount = fields.Float("Discount")
    date_purchased = fields.Datetime("Date Purchased")
    date_invoiced = fields.Datetime("Date Invoiced")
    date_paid = fields.Datetime("Date Paid")
    date_modified = fields.Datetime("Date Modified")
    date_added = fields.Datetime("Date Added")
    reference_id = fields.Char("Reference Id")
    purchase_request_data = fields.Char("Purchase Request Data")

    amount = fields.Monetary("Amount")
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    customer_id = fields.Many2one(
        "res.partner", string="Corporate", domain="[('customer_rank', '>', 0)]"
    )
    is_channel_incentive = fields.Boolean("Is Channel Incentive", default=False)
    customer_type = fields.Selection(related="customer_id.customer_type", store=True)
    corporate_reg_id = fields.Many2one(related="customer_id.corporate_region_id")
    com_id = fields.Many2one(related="corporate_reg_id.company_id", store=True)
    currency_id = fields.Many2one(
        "res.currency",
        string="Corporate Base Currency",
        related="customer_id.base_currency_id",
    )
    credit_consumed = fields.Monetary("Credit Consumed")
    amount_payable = fields.Monetary("Amount Payable")
    service_fee = fields.Monetary("Service Fee")
    vat_fee = fields.Monetary("Vat Fee")
    payment_id = fields.Many2one("account.payment")
    product_id = fields.Many2one("product.product", string="Brand")
    commission_entry_id = fields.Many2one(
        "account.move", string="Commission Entry", copy=False
    )
    order_lines = fields.One2many(
        "legacy.order.line", "order_id", copy=True, ondelete="cascade"
    )
    legacy_order_lines = fields.One2many(
        "legacy.gift.line", "order_id", copy=True, ondelete="cascade"
    )

    inv_status = fields.Selection(
        [("pending", "Pending"), ("invoiced", "Invoiced")], default="pending"
    )
    payment_status = fields.Selection(
        [("pending", "Pending"), ("paid", "Paid"), ("cancelled", "Cancelled")],
        default="pending",
    )
    cart_id = fields.Integer("Cart ID")
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("-2", "Cancelled"),
            ("-1", "Created"),
            ("0", "Paid"),
            ("1", "Sent"),
            ("3", "Accepted"),
            ("5", "Thanked"),
            ("6", "Redeemed"),
            ("8", "Expired"),
            ("9", "Utitlised"),
            ("invoice", "Entry Created"),
            ("entry_posted", "Entry Posted"),
        ],
        string="State",
        copy=False,
        default="pending",
    )
    move_ids = fields.Many2many("account.move", string="Entry", copy=False)

    corporate_categ_id = fields.Many2one(
        related="customer_id.corporate_categ_id", string="Corporate Category"
    )

    order_status = fields.Selection(
        [
            ("unaccounted", "Unaccounted"),
            ("draft", "Draft"),
            ("accounted", "Accounted"),
            ("paid", "Paid"),
        ],
        string="Order Status",
        compute="_compute_order_status",
        store=True,  # Store the computed value if needed
        default="unaccounted",
    )
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    return_picking_id = fields.Many2one(
        "stock.picking", string="Return Picking", copy=False
    )
    is_intercompany = fields.Boolean(
        compute="_compute_is_intercompany", string="Is Intercompany"
    )
    discount_amount_total = fields.Float(
        string="Total Base Discount",
        compute="_compute_total",
    )
    base_amount_total = fields.Float(
        string="Total Base Amount",
        compute="_compute_total",
    )

    @api.depends(
        "legacy_order_lines.discount_amount_in_base_currency",
        "legacy_order_lines.amount_in_base_currency"
    )
    def _compute_total(self):
        for rec in self:
            rec.discount_amount_total = sum(
                rec.legacy_order_lines.mapped(
                    "discount_amount_in_base_currency"
                )
            )
            rec.base_amount_total = sum(
                rec.legacy_order_lines.mapped("amount_in_base_currency")
            )

    @api.depends("com_id", "legacy_order_lines.retailer_id.company_id")
    def _compute_is_intercompany(self):
        for rec in self:
            rec.is_intercompany = False
            for line in rec.legacy_order_lines:
                if (
                    line.retailer_id.company_id
                    and line.retailer_id.company_id != rec.com_id
                ):
                    rec.is_intercompany = True
                    break

    @api.depends("move_ids", "move_ids.state", "move_ids.payment_state")
    def _compute_order_status(self):
        for record in self:
            move_ids = record.move_ids
            if not move_ids:
                record.order_status = "unaccounted"
            elif any(move.state == "draft" for move in move_ids):
                record.order_status = "draft"
            elif all(
                move.state == "posted" and move.payment_state != "paid"
                for move in move_ids
            ):
                record.order_status = "accounted"
            elif all(
                move.state == "posted" and move.payment_state == "paid"
                for move in move_ids
            ):
                record.order_status = "paid"
            else:
                record.order_status = (
                    "unaccounted"  # Fallback to default if none of the conditions match
                )

    def action_view_ret_picking(self):
        action = self.env.ref("stock.action_picking_tree_all").sudo().read()[0]
        form_view = [(self.env.ref("stock.view_picking_form").sudo().id, "form")]
        if "views" in action:
            action["views"] = form_view + [
                (state, view) for state, view in action["views"] if view != "form"
            ]
        else:
            action["views"] = form_view
        action["res_id"] = self.return_picking_id.sudo().id
        return action

    def action_view_picking(self):
        action = self.env.ref("stock.action_picking_tree_all").sudo().read()[0]
        form_view = [(self.env.ref("stock.view_picking_form").sudo().id, "form")]
        if "views" in action:
            action["views"] = form_view + [
                (state, view) for state, view in action["views"] if view != "form"
            ]
        else:
            action["views"] = form_view
        action["res_id"] = self.picking_id.sudo().id
        return action

    def create_picking(self):
        for rec in self:
            out_pick = (
                self.env["stock.picking.type"]
                .sudo()
                .search(
                    [
                        ("code", "=", "outgoing"),
                        ("company_id", "=", self.env.company.id),
                    ],
                    limit=1,
                )
            )
            out_picking = (
                self.env["stock.picking"]
                .sudo()
                .create(
                    {
                        "location_id": out_pick.sudo().default_location_src_id.id,
                        "location_dest_id": out_pick.sudo().default_location_dest_id.id,
                        "picking_type_id": out_pick.sudo().id,
                        "origin": rec.name,
                        "partner_id": rec.customer_id.id,
                        "immediate_transfer": False,
                        "company_id": out_pick.company_id.id,
                    }
                )
            )
            for line in rec.legacy_order_lines:
                self.env["stock.move"].sudo().create(
                    {
                        "name": line.product_id.name,
                        "product_id": line.product_id.id,
                        "product_uom_qty": 1,
                        "quantity_done": 1,
                        "picking_id": out_picking.id,
                        "picking_type_id": out_pick.sudo().id,
                        "location_id": out_pick.sudo().default_location_src_id.id,
                        "location_dest_id": out_pick.sudo().default_location_dest_id.id,
                    }
                )
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.picking_id = out_picking.id
            # rec.picking_ids |= out_picking

    def create_return(self):
        for rec in self:
            ret_out_pick = (
                self.env["stock.picking.type"]
                .sudo()
                .search(
                    [
                        ("code", "=", "outgoing"),
                        ("company_id", "=", self.env.company.id),
                    ],
                    limit=1,
                )
                .return_picking_type_id
            )
            out_picking = (
                self.env["stock.picking"]
                .sudo()
                .create(
                    {
                        "location_id": ret_out_pick.sudo().default_location_src_id.id,
                        "location_dest_id": ret_out_pick.sudo().default_location_dest_id.id,
                        "picking_type_id": ret_out_pick.sudo().id,
                        "origin": "Return of " + rec.picking_id.name,
                        "partner_id": rec.customer_id.id,
                        "immediate_transfer": False,
                        "company_id": ret_out_pick.company_id.id,
                    }
                )
            )
            for line in rec.legacy_order_lines:
                self.env["stock.move"].sudo().create(
                    {
                        "name": line.product_id.name,
                        "product_id": line.product_id.id,
                        "product_uom_qty": 1,
                        "quantity_done": 1,
                        "picking_id": out_picking.id,
                        "picking_type_id": ret_out_pick.sudo().id,
                        "location_id": ret_out_pick.sudo().default_location_src_id.id,
                        "location_dest_id": ret_out_pick.sudo().default_location_dest_id.id,
                    }
                )
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.return_picking_id = out_picking.id

    @api.model
    def create(self, values):
        values["name"] = self.env["ir.sequence"].next_by_code(
            "legacy.orders.order"
        ) or _("New")
        result = super(YggLegacyOrder, self).create(values)
        return result

    def action_reset(self):
        # Validate Company
        order_companies = self.mapped("com_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(_("Order company should match the current user's company."))
        for move_id in self.move_ids:
            move_id.button_draft()
            move_id.button_cancel()
            self.create_return()
        self.write(
            {
                "state": "pending",
                "move_ids": False,
            }
        )
        self.message_post(body="Entry reset done")

    def action_post_entries(self):
        ygg_so = self.env["ygg.legacy.order"].browse(self.env.context["active_ids"])
        for rec in ygg_so:
            for move_id in rec.move_ids:
                if move_id.state == "draft":
                    move_id.action_post()
            rec.state = "entry_posted"

    def _order_validation_check(self):
        # Check Retailer
        if any(not line.retailer_id for line in self.mapped("legacy_order_lines")):
            raise UserError(
                _("Oops! It looks like one or more lines are missing a retailer.")
            )

        # Check if move already created
        if self.move_ids:
            raise UserError(_("An entry already exists for this record."))

        # Validate Company
        order_companies = self.mapped("com_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(
                _(
                    "All orders should belong to the same company, and it should match the current user's company."
                )
            )

        # Check Corporate Categories
        corporate_categ_ids = self.mapped("corporate_categ_id")
        if not corporate_categ_ids or any(
            not all(
                [
                    x.property_account_income_id,
                    x.property_account_expense_id,
                    x.discount_account_id,
                ]
            )
            for x in corporate_categ_ids
        ):
            raise UserError(
                _(
                    "Some corporate categories are missing accounts or need configuration."
                )
            )

    def _create_move_line(
        self, name, account_id, partner_id, debit, credit, currency_id, amount_currency
    ):
        return (
            0,
            0,
            {
                "name": name,
                "account_id": account_id,
                "partner_id": partner_id,
                "debit": round(debit, 2),
                "credit": round(credit, 2),
                "currency_id": currency_id,
                "amount_currency": round(amount_currency, 2),
            },
        )

    def _get_move_lines(self, is_intercompany=None):
        order_company_lines = []
        retailer_company_lines = []
        intercompany_account_id = False
        ygg_currency = self.env["ygg.exchange.rate"]
        company_currency_id = self.com_id.currency_id

        # Retailer Lines
        retailer_lines = self.mapped("legacy_order_lines")
        for retailer in retailer_lines.mapped("retailer_id"):
            lines = retailer_lines.filtered(lambda x: x.retailer_id.id == retailer.id)
            currency_id = retailer.base_currency_id
            amount_in_retailer_currency = 0
            amount_in_company_currency = 0
            for line in lines:
                amount_in_retailer_currency += (
                    line.amount_in_currency
                    * ygg_currency.get_ygg_exchange_rate(
                        lines.currency_id.id, currency_id.id
                    )
                )
                amount_in_company_currency += (
                    line.amount_in_currency
                    * ygg_currency.get_ygg_exchange_rate(
                        lines.currency_id.id, company_currency_id.id
                    )
                )
            amount_in_secondary_company = (
                amount_in_company_currency
                * ygg_currency.get_ygg_exchange_rate(
                    company_currency_id.id, retailer.company_id.currency_id.id
                )
            )

            order_company_lines.append(
                self._create_move_line(
                    "Cost of Revenue",
                    self.corporate_categ_id.property_account_expense_id.id,
                    retailer.id,
                    amount_in_company_currency,
                    0.0,
                    currency_id.id,
                    amount_in_retailer_currency,
                )
            )

            retailer_company_lines.append(
                self._create_move_line(
                    "Merchant Payable Clearing",
                    currency_id.with_company(
                        retailer.company_id if is_intercompany else self.com_id
                    ).payable_clearing_acc_id.id,
                    retailer.id,
                    0.0,
                    amount_in_secondary_company,
                    currency_id.id,
                    -amount_in_retailer_currency,
                )
            )

            if is_intercompany:
                intercompany_account_id = self.env["intercompany.accounting"].search(
                    [
                        ("order_company_id", "=", self.com_id.id),
                        ("secondary_company_id", "=", retailer.company_id.id),
                    ],
                    limit=1,
                )
                if not intercompany_account_id:
                    raise UserError(_("Please set up intercompany accounts first."))

                retailer_company_lines.extend(
                    [
                        self._create_move_line(
                            "Intercompany Transaction",
                            intercompany_account_id.debit_account_id.id,
                            retailer.id,
                            amount_in_secondary_company,
                            0.0,
                            currency_id.id,
                            amount_in_retailer_currency,
                        ),
                    ]
                )
                order_company_lines.extend(
                    [
                        self._create_move_line(
                            "Intercompany Transaction",
                            intercompany_account_id.credit_account_id.id,
                            retailer.id,
                            0.0,
                            amount_in_company_currency,
                            currency_id.id,
                            -amount_in_retailer_currency,
                        )
                    ]
                )

        # Corporate Lines
        amount = sum(retailer_lines.mapped("amount_in_currency"))
        discount = sum(retailer_lines.mapped("discount_amount_in_base_currency"))
        discounted_amount = amount - discount

        corporate_currency_id = self.customer_id.base_currency_id
        amount_in_corporate_currency = 0
        amount_in_company_currency = 0
        discount_in_corporate_currency = 0
        discount_in_company_currency = 0
        for line in retailer_lines:
            amount_in_corporate_currency += (
                line.amount_in_currency
                * ygg_currency.get_ygg_exchange_rate(
                    lines.currency_id.id, corporate_currency_id.id
                )
            )
            amount_in_company_currency += (
                line.amount_in_currency
                * ygg_currency.get_ygg_exchange_rate(
                    lines.currency_id.id, company_currency_id.id
                )
            )

            discount_in_corporate_currency += (
                line.discount_amount_in_base_currency
                * ygg_currency.get_ygg_exchange_rate(
                    lines.currency_id.id, corporate_currency_id.id
                )
            )
            discount_in_company_currency += (
                line.discount_amount_in_base_currency
                * ygg_currency.get_ygg_exchange_rate(
                    lines.currency_id.id, company_currency_id.id
                )
            )

        order_company_lines.append(
            self._create_move_line(
                "Income",
                self.corporate_categ_id.property_account_income_id.id,
                self.customer_id.id,
                0.0,
                amount_in_company_currency,
                corporate_currency_id.id,
                -amount_in_corporate_currency,
            )
        )

        account_type = (
            "advance"
            if self.customer_id.customer_type in ["pre_paid", "special"]
            else "receivable"
        )
        order_company_lines.append(
            self._create_move_line(
                (
                    "Advance from Customers"
                    if account_type == "advance"
                    else "Account Receivable"
                ),
                self.customer_id.get_currency_account(account_type),
                self.customer_id.id,
                round(amount_in_company_currency, 2)
                - round(discount_in_company_currency, 2),
                0.0,
                corporate_currency_id.id,
                round(amount_in_corporate_currency, 2)
                - round(discount_in_corporate_currency, 2),
            )
        )

        if discount > 0:
            order_company_lines.append(
                self._create_move_line(
                    "Discount",
                    self.corporate_categ_id.discount_account_id.id,
                    self.customer_id.id,
                    discount_in_company_currency,
                    0.0,
                    corporate_currency_id.id,
                    discount_in_corporate_currency,
                )
            )

        return order_company_lines, retailer_company_lines, intercompany_account_id

    def _create_entry(self):
        account_move_obj = self.env["account.move"]
        move_ids = []

        # Retrieve move lines and intercompany account ID
        order_company_lines, retailer_company_lines, intercompany_account_id = (
            self._get_move_lines(is_intercompany=self.is_intercompany)
        )
        all_lines = order_company_lines + retailer_company_lines

        # date_purchased needs to be passed as accounting date
        date_purchased = convert_to_user_timezone(
            self.date_purchased, self.env.user.tz
        )

        if intercompany_account_id:
            # For intercompany, use specific journals for order and retailer entries
            order_journal_id = intercompany_account_id.order_journal_id
            retailer_journal_id = intercompany_account_id.secondary_journal_id

            # Create entry for order company lines with the designated order journal
            move_ids.append(
                account_move_obj.create(
                    {
                        "move_type": "entry",
                        "is_ygg_entry": True,
                        "ref": f"{self.name} [Recording of Sales - Order Company]",
                        "journal_id": order_journal_id.id,
                        "partner_id": self.customer_id.id,
                        "date": date_purchased,
                        "invoice_date_due": date_purchased,
                        "line_ids": order_company_lines,
                    }
                ).id
            )

            # Create entry for retailer company lines with the designated retailer journal
            move_ids.append(
                account_move_obj.create(
                    {
                        "move_type": "entry",
                        "is_ygg_entry": True,
                        "ref": f"{self.name} [Recording of Sales - Retailer Company]",
                        "journal_id": retailer_journal_id.id,
                        # "partner_id": self.customer_id.id,
                        "date": date_purchased,
                        "invoice_date_due": date_purchased,
                        "line_ids": retailer_company_lines,
                    }
                ).id
            )
        else:
            # Non-intercompany scenario: use legacy sales journal for all lines
            legacy_sales_journal_id = self.com_id.legacy_sales_journal_id

            move_ids.append(
                account_move_obj.create(
                    {
                        "move_type": "entry",
                        "is_ygg_entry": True,
                        "ref": f"{self.name} [Recording of Sales]",
                        "journal_id": legacy_sales_journal_id.id,
                        "partner_id": self.customer_id.id,
                        "date": date_purchased,
                        "invoice_date_due": date_purchased,
                        "line_ids": all_lines,
                    }
                ).id
            )

        # Additional actions after entries creation
        self.create_picking()
        self.return_picking_id = False
        self.write({"move_ids": [(6, 0, move_ids)], "state": "invoice"})

    def action_create_entry(self):
        BATCH_SIZE = 100  # Define the batch size

        if not self:
            order_ids = self.env["ygg.legacy.order"].browse(
                self.env.context.get("active_ids", [])
            )
        else:
            order_ids = self

        # Process order_ids in batches
        for i in range(0, len(order_ids), BATCH_SIZE):
            batch = order_ids[i : i + BATCH_SIZE]
            for order_id in batch:
                order_id._order_validation_check()
                order_id._create_entry()
                order_id.message_post(body="Entry Created")

            # Commit after processing each batch
            self.env.cr.commit()

    def view_entry(self):
        if self.move_ids:
            return {
                "type": "ir.actions.act_window",
                "name": "Entry",
                "view_mode": "tree,form",
                "domain": [("id", "in", self.move_ids.ids)],
                "res_model": "account.move",
                "context": "{'create': False}",
            }


class LegacyOrderLine(models.Model):
    _name = "legacy.order.line"

    order_id = fields.Many2one("ygg.legacy.order", force_save=True)
    product_id = fields.Many2one(
        "product.product", string="Product", compute="compute_product_id"
    )
    retailer_id = fields.Many2one(
        "res.partner", string="Retailer", related="product_id.retailer_id"
    )
    currency_id = fields.Many2one(
        "res.currency", string="Currency", compute="compute_currency_id"
    )
    country_id = fields.Many2one(
        "res.country", string="Country", compute="compute_country_id"
    )
    platform_fee_vat = fields.Monetary("Platform Vat Fee")
    platform_fee_pct = fields.Monetary("Platform PCT Fee")
    currency = fields.Char("Currency")
    platform_fee_vat_pct = fields.Monetary("Platform Vat PCT Fee")
    receiver_email = fields.Char("Receiver Email")
    brand_code = fields.Char("Brand Code")
    due_date = fields.Datetime("Due Date")
    platform_fee_vat_aed = fields.Float("Platform Vat PCT Fee in AED")
    platform_fee = fields.Monetary("Platform Fee")
    country = fields.Char("Country")
    amount = fields.Monetary("Amount")
    commission_value = fields.Float("Commission")
    sold_on = fields.Date("Sold On")
    platform_fee_aed = fields.Monetary("Platform Fee in AED")
    comm_calculated = fields.Boolean(default=False)

    @api.depends("brand_code")
    @api.onchange("brand_code")
    def compute_product_id(self):
        for rec in self:
            rec.product_id = self.env["product.product"].search(
                [("product_code", "=", rec.brand_code)]
            )

    @api.depends("currency")
    @api.onchange("currency")
    def compute_currency_id(self):
        for rec in self:
            rec.currency_id = self.env["res.currency"].search(
                [("name", "=", rec.currency)]
            )

    @api.depends("country")
    @api.onchange("country")
    def compute_country_id(self):
        for rec in self:
            rec.country_id = self.env["res.country"].search(
                [("code", "=", rec.country)]
            )

    @api.onchange("product_qty", "price_unit")
    def _onchange_sub_total(self):
        self.sub_total = self.product_qty * self.price_unit


class LegacyGiftLine(models.Model):
    _name = "legacy.gift.line"

    order_id = fields.Many2one("ygg.legacy.order", force_save=True)
    ygg_record_id = fields.Integer("Order ID", copy=False, index="btree_not_null")
    product_id = fields.Many2one("product.product", string="Product")
    corporate_id = fields.Many2one(
        "res.partner", string="Corporate", domain="[('customer_rank', '>', 0)]"
    )
    retailer_id = fields.Many2one(
        "res.partner", string="Retailer", related="product_id.retailer_id"
    )
    currency_id = fields.Many2one("res.currency", string="Currency")
    currency = fields.Char("Currency")
    company_id = fields.Many2one(
        "res.company", string="Company", related="order_id.com_id"
    )
    vat_amount = fields.Monetary("VAT Amount")
    amount_in_currency = fields.Monetary("Amount in Currency")
    discounted_amount = fields.Float("Discounted Amount (AED)")
    discount_amount = fields.Float("Discount Amount")
    discount_fixed = fields.Float("Discount Fixed")
    commission_value = fields.Float("Commission (AED)")
    sold_on = fields.Datetime("Sold On")
    redeemed_date = fields.Datetime("Redeemed On")
    fulfillment_date = fields.Datetime("Fulfilled On")
    cancelled_date = fields.Datetime("Cancelled On")
    expiry_date = fields.Datetime("Expiry Date")
    discount_percentage = fields.Float("Discount Percentage")
    discount_per = fields.Float("Discount %", compute="compute_discount_per")
    corporate_currency_id = fields.Many2one(
        "res.currency", string="Currency", related="order_id.currency_id"
    )
    discount_amount_in_base_currency = fields.Float("Discount Amount in Base Currency")
    comm_calculated = fields.Boolean(default=False)
    ygg_order_id = fields.Integer(related="order_id.ygg_record_id")
    commission_rate = fields.Char("Commission Rate")
    exchange_rate = fields.Float(
        string="FX Rate",
        compute="_compute_settlement_amount",
    )
    amount_in_aed = fields.Float("Amount (AED)")
    settlement_currency_id = fields.Many2one(
        related="product_id.retailer_id.base_currency_id"
    )
    amount_in_settlement_currency = fields.Monetary(
        string="Amount (Settlement Currency)",
        currency_field="settlement_currency_id",
        compute="_compute_settlement_amount",
    )
    amount_in_base_currency = fields.Monetary(
        compute='_compute_amount_in_base_currency',
        currency_field="corporate_currency_id",
        string='Base Amount',
    )

    # Offers and Deals

    loc_client_funded_amount = fields.Float(string='Client Funded - Top up (Local Currency)')
    client_funded_amount = fields.Float(string='Client Funded - Top up (AED)')
    client_funded_per = fields.Float(string='Client Funded - Top up (%)')
    loc_merchant_funded_amount = fields.Float(string='Merchant Funded - Top up (Local Currency)')
    merchant_funded_amount = fields.Float(string='Merchant Funded - Top up (AED)')
    merchant_funded_per = fields.Float(string='Merchant Funded - Top up (%)')
    funding_type = fields.Char(string='Funding Type')

    @api.depends('currency_id', 'corporate_currency_id', 'amount_in_currency')
    def _compute_amount_in_base_currency(self):
        exchange_rate_model = self.env["ygg.exchange.rate"]  # Cache the model
        for record in self:
            if record.corporate_currency_id == record.currency_id:
                # If both currencies are the same, no conversion is needed
                record.amount_in_base_currency = record.amount_in_currency
            else:
                # Fetch exchange rate and compute the base amount
                exchange_rate = exchange_rate_model.get_ygg_exchange_rate(
                    record.currency_id.id, 
                    record.corporate_currency_id.id
                )
                record.amount_in_base_currency = record.amount_in_currency * exchange_rate


    @api.depends("amount_in_settlement_currency")
    def _compute_settlement_amount(self):
        for record in self:
            fx_rate = self.env["ygg.exchange.rate"].get_ygg_exchange_rate(
                from_currency=record.currency_id.id,
                to_currency=record.settlement_currency_id.id,
            )
            record.amount_in_settlement_currency = record.amount_in_currency * fx_rate
            record.exchange_rate = fx_rate

    @api.depends("amount_in_currency")
    def compute_discount_per(self):
        for rec in self:
            brand_discount = self.env["ygg.brand.discount"].search(
                [
                    ("corporate_id", "=", rec.corporate_id.id),
                    ("brand_id", "=", rec.product_id.id),
                ],
                limit=1,
            )
            rec.discount_per = brand_discount.discount_percentage
