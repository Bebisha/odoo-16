import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError

from ..services.core.utils import convert_to_user_timezone, chunks

logger = logging.getLogger(__name__)


class MyRewardsOrder(models.Model):
    _name = "my.rewards.order"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "My Rewards Orders"
    _rec_name = "order_id"
    _order = "id desc"

    order_id = fields.Char("Order ID")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False, index="btree_not_null")
    db_name = fields.Char("Database name")
    amount = fields.Monetary("Amount")
    created_on = fields.Datetime("Order Date")
    modified_on = fields.Datetime("Modified On")
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("completed", "Completed"),
            ("invoice", "Entry Created"),
            ("entry_posted", "Entry Posted"),
            ("cancelled", "Cancelled"),
        ],
        string="Order Status",
        default="pending",
        copy=False,
    )
    country_id = fields.Many2one("res.country", string="Country")
    customer_id = fields.Many2one("res.partner", string="Corporate")
    corporate_region_id = fields.Many2one(related="customer_id.corporate_region_id")
    company_id = fields.Many2one(related="corporate_region_id.company_id")
    currency_id = fields.Many2one("res.currency", string="Order Currency")
    credit_consumed = fields.Monetary("Credit Consumed")
    amount_payable = fields.Monetary("Amount Payable")
    service_fee = fields.Monetary("Service Fee")
    vat_fee = fields.Monetary("Vat Fee")
    payment_id = fields.Many2one("account.payment")
    product_id = fields.Many2one("product.product", string="Brand")
    sale_id = fields.Many2one("sale.order", string="Sale Order", copy=False)
    move_ids = fields.Many2many("account.move", string="Entry", copy=False)
    commission_entry_id = fields.Many2one(
        "account.move", string="Commission Entry", copy=False
    )
    order_lines = fields.One2many("my.rewards.order.line", "order_id", copy=True)
    inv_status = fields.Selection(
        [("pending", "Pending"), ("invoiced", "Invoiced")], default="pending"
    )
    corporate_categ_id = fields.Many2one(
        related="customer_id.corporate_categ_id", string="Corporate Category"
    )
    corporate_base_currency_id = fields.Many2one(
        related="customer_id.base_currency_id", string="Corporate Base Currency"
    )
    amount_in_corporate_base_currency = fields.Monetary(
        "Amount in Corporate Base Currency", currency_field="corporate_base_currency_id"
    )
    cart_id = fields.Integer("Cart ID")
    gift_id = fields.Integer("Gift ID")
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    return_picking_id = fields.Many2one(
        "stock.picking", string="Return Picking", copy=False
    )
    customer_type = fields.Selection(related="customer_id.customer_type", store=True)
    ecom_gifts_ids = fields.Many2many("ecom.gifts", compute="compute_gifts")
    is_inter_company = fields.Boolean(
        compute="_compute_is_inter_company", string="Is Inter-company",
    )
    discount_amount_total = fields.Float(
        string="Total Base Discount", compute="_compute_total"
    )
    base_amount_total = fields.Float(
        string="Total Base Amount", compute="_compute_total"
    )

    @api.depends(
        "order_lines.discount_amount_in_base_currency",
        "order_lines.sub_total",
    )
    def _compute_total(self):
        for rec in self:
            rec.discount_amount_total = sum(
                rec.order_lines.mapped("discount_amount_in_base_currency")
            )
            total_amount = 0
            for line in rec.order_lines:
                total_amount += (
                    line.product_qty * line.price_unit
                    - line.discount_amount_in_base_currency
                )
            rec.base_amount_total = total_amount

    @api.depends("move_ids.state")
    def compute_order_status(self):
        state_mapping = [
            ("cancelled", lambda moves: any(move.state == "cancel" for move in moves)),
            ("invoice", lambda moves: any(move.state == "draft" for move in moves)),
            ("entry_posted",
             lambda moves: any(move.state == "posted" for move in moves)),
        ]

        for record in self:
            move_ids = record.move_ids

            if not move_ids:
                record.state = "pending"
                continue

            for state, condition in state_mapping:
                if condition(move_ids):
                    record.state = state
                    break
            else:
                record.state = "completed"

    @api.depends("order_lines", "order_lines.fulfilled_order_id")
    def compute_gifts(self):
        for rec in self:
            rec.ecom_gifts_ids = [(6, 0, rec.order_lines.mapped("ecom_gifts_ids").ids)]

    @api.depends("is_inter_company")
    def _compute_is_inter_company(self):
        for rec in self:
            rec.is_inter_company = False
            for line in rec.order_lines:
                if retailer_company_id := line.retailer_id.company_id:
                    if retailer_company_id != rec.company_id:
                        rec.is_inter_company = True
                        break

    def action_view_gifts(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Gifts",
            "view_mode": "tree,form",
            "res_model": "ecom.gifts",
            "domain": [("id", "in", self.ecom_gifts_ids.ids)],
            "context": "{'create': False}",
        }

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
                        "origin": rec.order_id,
                        "partner_id": rec.customer_id.id,
                        "immediate_transfer": False,
                        "company_id": out_pick.company_id.id,
                    }
                )
            )
            for line in rec.order_lines:
                self.env["stock.move"].sudo().create(
                    {
                        "name": line.product_id.name,
                        "product_id": line.product_id.id,
                        "product_uom_qty": line.product_qty,
                        "quantity_done": line.product_qty,
                        "picking_id": out_picking.id,
                        "picking_type_id": out_pick.sudo().id,
                        "location_id": out_pick.sudo().default_location_src_id.id,
                        "location_dest_id": out_pick.sudo().default_location_dest_id.id,
                    }
                )
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.picking_id = out_picking.id

    def create_return(self):
        for rec in self:
            if rec.picking_id:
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
                for line in rec.order_lines:
                    self.env["stock.move"].sudo().create(
                        {
                            "name": line.product_id.name,
                            "product_id": line.product_id.id,
                            "product_uom_qty": line.product_qty,
                            "quantity_done": line.product_qty,
                            "picking_id": out_picking.id,
                            "picking_type_id": ret_out_pick.sudo().id,
                            "location_id": ret_out_pick.sudo().default_location_src_id.id,
                            "location_dest_id": ret_out_pick.sudo().default_location_dest_id.id,
                        }
                    )
                out_picking.action_confirm()
                out_picking.button_validate()

                rec.return_picking_id = out_picking.id

    def action_reset(self):
        order_companies = self.mapped("company_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(_("Order company should match the current user's company."))

        for move_id in self.move_ids:
            move_id.button_draft()
            move_id.button_cancel()
            self.create_return()

        self.write({"state": "pending", "move_ids": False})

    def action_post_entries(self):
        ygg_so = self.env["my.rewards.order"].browse(self.env.context["active_ids"])
        for rec in ygg_so:
            if rec.move_id.state == "draft":
                rec.move_id.action_post()
                rec.state = "entry_posted"

    def _order_validation_check(self):
        if any(not line.retailer_id for line in self.mapped("order_lines")):
            raise UserError(
                _("Oops! It looks like one or more lines are missing a retailer.")
            )

        if self.move_ids:
            raise UserError(_("An entry already exists for this record."))

        order_companies = self.mapped("company_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(
                _(
                    "All orders should belong to the same company, and it should match "
                    "the current user's company."
                )
            )

        corporate_categories = self.mapped("corporate_categ_id")
        if not corporate_categories or any(
            not all(
                [
                    category.discount_account_id,
                    category.property_account_income_id,
                    category.property_account_expense_id,
                ]
            )
            for category in corporate_categories
        ):
            raise UserError(
                _(
                    "Some corporate categories are missing accounts or need configuration."
                )
            )

    def get_inter_company_account_id(self, retailer):
        """
        Returns ad inter_company account id from a retailer.
        """
        return self.env["intercompany.accounting"].search(  # NOQA
            [
                ("order_company_id", "=", self.company_id.id),
                ("secondary_company_id", "=", retailer.company_id.id),
            ],
            limit=1,
        )

    @staticmethod
    def _create_move_line(**kwargs):
        """
        A Static method to create a move line according to params provided.
        """
        return (
            0,
            0,
            dict(
                name=kwargs.get("name"),
                account_id=kwargs.get("account_id"),
                partner_id=kwargs.get("partner_id"),
                debit=round(kwargs.get("debit"), 2),
                credit=round(kwargs.get("credit"), 2),
                currency_id=kwargs.get("currency_id"),
                amount_currency=round(kwargs.get("amount_currency"), 2),
            ),
        )

    def get_move_lines(self, retailer_lines, is_inter_company=False):
        order_company_lines = []
        retailer_company_lines = []
        inter_company_account_id = False
        company_currency_id = self.company_id.currency_id
        ygg_currency = self.env["ygg.exchange.rate"]
        for retailer in retailer_lines.mapped("retailer_id"):
            currency_id = retailer.base_currency_id
            lines = retailer_lines.filtered(lambda x: x.retailer_id.id == retailer.id)
            amount_in_company_currency, amount_in_retailer_currency = 0, 0
            for line in lines:
                amount_in_retailer_currency += (
                    line.price_unit
                    * ygg_currency.get_ygg_exchange_rate(
                        line.currency_id.id, currency_id.id
                    )
                )
                amount_in_company_currency += (
                    line.price_unit
                    * ygg_currency.get_ygg_exchange_rate(
                        line.currency_id.id, company_currency_id.id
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
                    credit=0.0,
                    name="Cost of Revenue",
                    partner_id=retailer.id,
                    currency_id=currency_id.id,
                    debit=amount_in_company_currency,
                    amount_currency=amount_in_retailer_currency,
                    account_id=self.corporate_categ_id.property_account_expense_id.id,
                )
            )

            company = retailer.company_id if is_inter_company else self.company_id
            currency_acc_id = currency_id.with_company(company)
            retailer_company_lines.append(
                self._create_move_line(
                    debit=0.0,
                    partner_id=retailer.id,
                    currency_id=currency_id.id,
                    name="Merchant Payable Clearing",
                    credit=amount_in_secondary_company,
                    amount_currency=-amount_in_retailer_currency,
                    account_id=currency_acc_id.payable_clearing_acc_id.id,
                )
            )

            if is_inter_company:
                inter_company_account_id = self.get_inter_company_account_id(retailer)
                if not inter_company_account_id:
                    raise UserError(_("Please set up inter-company accounts first."))

                retailer_company_lines.append(
                    self._create_move_line(
                        credit=0.0,
                        partner_id=retailer.id,
                        currency_id=currency_id.id,
                        name="Intercompany Transaction",  # NOQA
                        debit=amount_in_secondary_company,
                        amount_currency=amount_in_retailer_currency,
                        account_id=inter_company_account_id.debit_account_id.id,
                    )
                )
                order_company_lines.append(
                    self._create_move_line(
                        debit=0.0,
                        partner_id=retailer.id,
                        currency_id=currency_id.id,
                        name="Intercompany Transaction",  # NOQA
                        credit=amount_in_company_currency,
                        amount_currency=-amount_in_retailer_currency,
                        account_id=inter_company_account_id.credit_account_id.id,
                    )
                )
        return order_company_lines, retailer_company_lines, inter_company_account_id

    def get_second_move_lines(self, retailer_lines, decimal_places=2):
        order_company_lines = []
        ygg_currency = self.env["ygg.exchange.rate"]
        company_currency_id = self.company_id.currency_id
        amount_in_corporate_currency, amount_in_company_currency = 0, 0
        discount_in_corporate_currency, discount_in_company_currency = 0, 0
        corporate_currency_id = self.customer_id.base_currency_id
        discount = sum(retailer_lines.mapped("discount_amount_in_base_currency"))
        for line in retailer_lines:
            rate_in_corp = ygg_currency.get_ygg_exchange_rate(
                line.currency_id.id, corporate_currency_id.id
            )
            rate_in_comp = ygg_currency.get_ygg_exchange_rate(
                line.currency_id.id, company_currency_id.id
            )
            amount_in_corporate_currency += line.price_unit * rate_in_corp
            amount_in_company_currency += line.price_unit * rate_in_comp
            discount_in_corporate_currency += (
                line.discount_amount_in_base_currency * rate_in_corp
            )
            discount_in_company_currency += (
                line.discount_amount_in_base_currency * rate_in_comp
            )

        order_company_lines.append(
            self._create_move_line(
                debit=0.0,
                name="Income",
                partner_id=self.customer_id.id,
                credit=amount_in_company_currency,
                currency_id=corporate_currency_id.id,
                amount_currency=-amount_in_corporate_currency,
                account_id=self.corporate_categ_id.property_account_income_id.id,
            )
        )
        account_type, line_name = (
            ("advance", "Advance from Customers")
            if self.customer_id.customer_type in ["pre_paid", "special"]
            else ("receivable", "Account Receivable")
        )
        debit = (
            round(amount_in_company_currency, decimal_places)
            - round(discount_in_company_currency, decimal_places)
        )
        amount_in_currency = (
            round(amount_in_corporate_currency, decimal_places)
            - round(discount_in_corporate_currency, decimal_places)
        )
        order_company_lines.append(
            self._create_move_line(
                credit=0.0,
                debit=debit,
                name=line_name,
                partner_id=self.customer_id.id,
                amount_currency=amount_in_currency,
                currency_id=corporate_currency_id.id,
                account_id=self.customer_id.get_currency_account(account_type),
            )
        )
        if discount > 0:
            order_company_lines.append(
                self._create_move_line(
                    credit=0.0,
                    name="Discount",
                    partner_id=self.customer_id.id,
                    debit=discount_in_company_currency,
                    currency_id=corporate_currency_id.id,
                    amount_currency=discount_in_corporate_currency,
                    account_id=self.corporate_categ_id.discount_account_id.id,
                )
            )
        return order_company_lines

    def _create_entry(self):
        move_ids = []
        inter_company = self.is_inter_company
        account_move_obj = self.env["account.move"]
        retailer_lines = self.mapped("order_lines")
        date_purchased = convert_to_user_timezone(self.created_on, self.env.user.tz)
        move_lines = self.get_second_move_lines(retailer_lines)  # NOQA
        (
            base_order_company_lines,
            retailer_company_lines,
            inter_company_account_id,
        ) = self.get_move_lines(retailer_lines, inter_company)
        order_company_lines = base_order_company_lines + move_lines
        all_lines = order_company_lines + retailer_company_lines

        def create_inter_company_move_ids():
            nonlocal move_ids
            order_journal_id = inter_company_account_id.order_journal_id
            retailer_journal_id = inter_company_account_id.secondary_journal_id
            move_ids.extend(
                [
                    account_move_obj.create(
                        dict(
                            move_type="entry",
                            is_ygg_entry=True,
                            date=date_purchased,
                            line_ids=order_company_lines,
                            journal_id=order_journal_id.id,
                            partner_id=self.customer_id.id,
                            invoice_date_due=date_purchased,
                            ref="%s [Recording of Sales - Order Company]"
                            % self.order_id,
                        )
                    ).id,
                    account_move_obj.create(
                        dict(
                            move_type="entry",
                            is_ygg_entry=True,
                            date=date_purchased,
                            invoice_date_due=date_purchased,
                            line_ids=retailer_company_lines,
                            journal_id=retailer_journal_id.id,
                            ref=f"%s [Recording of Sales - Retailer Company]"
                            % self.order_id,
                        )
                    ).id,
                ]
            )

        def create_non_inter_company_move_ids():
            nonlocal move_ids
            legacy_sales_journal_id = self.company_id.legacy_sales_journal_id
            move_ids.append(
                account_move_obj.create(
                    dict(
                        move_type="entry",
                        is_ygg_entry=True,
                        line_ids=all_lines,
                        date=date_purchased,
                        partner_id=self.customer_id.id,
                        invoice_date_due=date_purchased,
                        journal_id=legacy_sales_journal_id.id,
                        ref="%s [Recording of Sales]" % self.order_id,
                    )
                ).id
            )

        inter_company_account_id and create_inter_company_move_ids()
        if inter_company_account_id is False:
            create_non_inter_company_move_ids()

        self.create_picking()
        self.return_picking_id = False
        self.write({"move_ids": [(6, 0, move_ids)], "state": "invoice"})

    def action_create_entry(self):
        if not self:
            ids = self.env.context.get("active_ids", [])
            order_ids = self.env["my.rewards.order"].browse(ids)
        else:
            order_ids = self

        for chunk in chunks(order_ids, 100):
            for order_id in chunk:
                order_id._order_validation_check()  # NOQA
                order_id._create_entry()  # NOQA
                order_id.message_post(body="Entry Created")
            self.env.cr.commit()

    def view_entry(self):
        self.ensure_one()
        if self.move_ids:
            return {
                "type": "ir.actions.act_window",
                "name": "Entry",
                "view_mode": "tree,form",
                "domain": [("id", "in", self.move_ids.ids)],
                "res_model": "account.move",
                "context": "{'create': False}",
            }

    def view_sale(self):
        self.ensure_one()
        if self.sale_id:
            return {
                "type": "ir.actions.act_window",
                "name": "Sale Order",
                "view_mode": "form",
                "res_id": self.sale_id.id,
                "res_model": "sale.order",
                "context": "{'create': False}",
            }

    def create_so(self):
        if self.customer_id:
            lines = []
            for l in self.order_lines:
                lines.append(
                    (
                        0,
                        0,
                        {
                            "product_id": l.product_id.id,
                            "product_uom_qty": l.product_qty,
                            "tax_id": False,
                            "price_unit": l.price_unit,
                        },
                    )
                )
            sale_obj = self.env["sale.order"].create(
                {
                    "partner_id": self.customer_id.id,
                    "order_line": lines,
                }
            )
            self.sale_id = sale_obj.id
            sale_obj.ygg_sale_order_id = self.id
            sale_obj.action_confirm()
            self.state = "completed"


class MyRewardsOrderLine(models.Model):
    _name = "my.rewards.order.line"

    order_id = fields.Many2one("my.rewards.order")
    product_id = fields.Many2one("product.product", string="Product")
    corporate_categ_id = fields.Many2one(
        related="partner_id.corporate_categ_id", string="Corporate Category"
    )
    partner_id = fields.Many2one("res.partner", string="Corporate")
    product_qty = fields.Float("Quantity")
    price_unit = fields.Float("Price Unit")
    sub_total = fields.Float("Sub Total", compute="_compute_sub_total")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False, index="btree_not_null")
    commission_amount = fields.Float("Commission Amount")
    retailer_id = fields.Many2one(
        related="product_id.retailer_id",
        string="Retailer",
        domain="[('supplier_rank', '>', 0)]"
    )
    redemption_date = fields.Date(string="Date Redeemed")
    fulfilled_on = fields.Date(string="Date Sold/Issuance")
    fulfilled_order_id = fields.Integer("Fulfilled Order ID")
    comm_calculated = fields.Boolean(default=False, copy=False)
    company_id = fields.Many2one(
        "res.company", string="Company", compute="compute_company_id"
    )
    currency_id = fields.Many2one("res.currency", string="Currency")

    delivery_status = fields.Selection(
        [
            ("created", "Created"),
            ("accepted", "Accepted"),
            ("paid", "Paid"),
            ("sent", "Sent"),
            ("redeemed", "Redeemed"),
            ("تم الإرسال", "Has been sent"),
            ("تم القبول", "It has been accepted"),
            ("cancelled", "Cancelled"),
            ("utilized", "Utilised"),
            ("failed", "Failed"),
            ("expired", "Expired"),
        ]
    )
    ecom_gifts_ids = fields.Many2many("ecom.gifts", compute="compute_gifts")
    check_has_gift = fields.Boolean(compute="compute_has_gift")
    has_gift = fields.Boolean("Has Gifts")
    discount_amount_in_base_currency = fields.Monetary("Discount Amount in Base Currency")
    ygg_order_id = fields.Char(related="order_id.order_id", string="Order ID")
    settlement_currency_id = fields.Many2one(
        related="product_id.retailer_id.base_currency_id"
    )
    corporate_base_currency_id = fields.Many2one(
        related="order_id.corporate_base_currency_id"
    )
    commission_rate = fields.Char("Commission Rate")
    amount_in_settlement_currency = fields.Monetary(
        string="Amount (Settlement Currency)",
        currency_field="settlement_currency_id",
        compute="_compute_settlement_amount",
    )
    exchange_rate = fields.Float(string="FX Rate", compute="_compute_settlement_amount")
    amount_in_aed = fields.Float(string="Amount (AED)")

    @api.depends("amount_in_settlement_currency")
    def _compute_settlement_amount(self):
        for record in self:
            fx_rate = self.env["ygg.exchange.rate"].get_ygg_exchange_rate(
                from_currency=record.currency_id.id,
                to_currency=record.settlement_currency_id.id,
            )
            record.amount_in_settlement_currency = record.price_unit * fx_rate
            record.exchange_rate = fx_rate

    @api.depends("ecom_gifts_ids")
    def compute_has_gift(self):
        self.check_has_gift = True if self.ecom_gifts_ids else False
        self.has_gift = True if self.ecom_gifts_ids else False

    @api.depends("fulfilled_order_id")
    def compute_gifts(self):
        for rec in self:
            if rec.fulfilled_order_id and rec.delivery_status == "utilised":
                ecom_gifts_ids = (
                    self.env["ecom.gifts"]
                    .search([("legacy_gift_id", "=", rec.fulfilled_order_id)])
                    .filtered(lambda x: not x.product_id.is_generic)
                )
                gifts_ids = ecom_gifts_ids.ids
                if ecom_gifts_ids:
                    spend_logs = self.env["ecom.spend.log.entry"].search(
                        [("root_id", "=", ecom_gifts_ids.id)]
                    )
                    child_gifts = spend_logs.mapped("child_id").filtered(
                        lambda x: x.status != "utilised" and not x.product_id.is_generic
                    )
                    parent_gifts = spend_logs.mapped("child_id").filtered(
                        lambda x: x.status != "utilised" and not x.product_id.is_generic
                    )
                    gifts = child_gifts.ids + parent_gifts.ids
                    gifts_ids = gifts if gifts else gifts_ids
                rec.ecom_gifts_ids = [(6, 0, gifts_ids)]
                rec.ecom_gifts_ids.write({"order_id": rec.order_id.ygg_record_id})
            else:
                rec.ecom_gifts_ids = False

    @api.depends("currency_id")
    @api.onchange("currency_id")
    def compute_company_id(self):
        for rec in self:
            company = (
                self.env["res.company"]
                .sudo()
                .search([("currency_id", "=", rec.currency_id.id)], limit=1)
            )
            rec.company_id = company.id

    @api.depends("product_qty", "price_unit", "discount_amount_in_base_currency")
    def _compute_sub_total(self):
        self.sub_total = (
            self.product_qty * self.price_unit - self.discount_amount_in_base_currency
        )

    @api.onchange("product_id")
    def _onchange_product(self):
        self.retailer_id = self.product_id.retailer_id.id


class MyRewardsOrderOffers(models.Model):
    _name = "my.rewards.order.offers"

    my_order_line_id = fields.Many2one("my.rewards.order.line")
    gift_id = fields.Integer("Gift ID")
    gift_offer_id = fields.Integer("Gift Offer ID")
    order_amount = fields.Float("Order Amount")
    order_currency_id = fields.Many2one("res.currency", string="Order Currency")
