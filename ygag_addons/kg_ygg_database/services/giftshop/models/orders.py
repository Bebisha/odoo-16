from datetime import date

from odoo import fields, models, api, _
from odoo.exceptions import UserError
from ...core.utils import convert_to_user_timezone, chunks


class GiftShopOrders(models.Model):
    _name = "gift.shop.orders"
    _rec_name = "ygg_record_id"
    _description = "Gift Shop Order"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    created_on = fields.Datetime("Date Added")
    name = fields.Char("Name", default="New", required=True, readonly=True)
    modified_on = fields.Datetime("Modified On")
    amount = fields.Monetary("Amount")
    sub_total = fields.Monetary(compute="compute_subtotal")
    brand_id = fields.Many2one("product.product", "Brand")
    country_id = fields.Many2one("res.country", "Country")
    corporate_id = fields.Many2one("res.partner", "Corporate")
    corporate_region_id = fields.Many2one(related="corporate_id.corporate_region_id")
    company_id = fields.Many2one(related="corporate_region_id.company_id", store=True)
    currency_id = fields.Many2one("res.currency", "Corporate Base Currency")
    ygg_record_id = fields.Char("YGG Record ID", copy=False)
    order_id = fields.Char("Order ID", copy=False)
    ygg_db_name = fields.Char("YGG DB Name")
    db_name = fields.Char("DB Name")
    shop_gift_ids = fields.Many2many(
        "gift.shop.gifts", string="Gift Shop Gifts", compute="compute_gifts"
    )
    corporate_categ_id = fields.Many2one(
        related="corporate_id.corporate_categ_id", string="Corporate Category"
    )
    quantity_ordered = fields.Integer("Quantity Ordered")
    comm_calculated = fields.Boolean(default=False)
    return_picking_id = fields.Many2one(
        "stock.picking", string="Return Picking", copy=False
    )
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    move_ids = fields.Many2many(
        string="Move",
        comodel_name="account.move",
        relation="account_move_gs_rel",
        column1="account_move_id",
        column2="gs_id",
    )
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
        compute="compute_order_status",
    )
    order_lines = fields.One2many("gift.shop.order.line", "code_order_id")
    invoicing_type = fields.Selection(
        [
            ("gift_activation", "Activation-based Invoicing"),
            ("gift_creation", "Issuance-based Invoicing"),
        ],
        string="Invoicing Type",
    )
    is_inter_company = fields.Boolean(
        compute="_compute_is_inter_company",
        string="Is Inter-company",
    )

    @api.depends("is_inter_company")
    def _compute_is_inter_company(self):
        for rec in self:
            rec.is_inter_company = False
            for line in rec.order_lines:
                if retailer_company_id := line.retailer_id.company_id:
                    if retailer_company_id != rec.company_id:
                        rec.is_inter_company = True
                        break

    @api.depends("move_ids.state")
    def compute_order_status(self):
        state_mapping = [
            ("cancelled", lambda moves: any(move.state == "cancel" for move in moves)),
            ("invoice", lambda moves: any(move.state == "draft" for move in moves)),
            (
                "entry_posted",
                lambda moves: any(move.state == "posted" for move in moves),
            ),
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

    @api.depends("order_lines")
    def compute_gifts(self):
        for rec in self:
            rec.shop_gift_ids = [(6, 0, rec.order_lines.mapped("shop_gift_ids").ids)]

    def action_view_gifts(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Gift Shop - Gifts",
            "view_mode": "tree",
            "res_model": "gift.shop.gifts",
            "domain": [("id", "in", self.shop_gift_ids.ids)],
            "context": "{'create': False}",
        }

    @api.depends("quantity_ordered", "amount")
    @api.onchange("quantity_ordered", "amount")
    def compute_subtotal(self):
        for rec in self:
            rec.sub_total = rec.quantity_ordered * rec.amount

    @api.model
    def create(self, vals):
        vals["name"] = self.env["ir.sequence"].next_by_code("gift.shop.orders") or _(
            "New"
        )
        res = super(GiftShopOrders, self).create(vals)
        return res

    def action_post_entries(self):
        ygg_so = self.env["gift.shop.orders"].browse(self.env.context["active_ids"])
        for rec in ygg_so:
            for move_id in rec.move_ids:
                if move_id.state == "draft":
                    move_id.action_post()
                    rec.state = "entry_posted"

    @api.depends("code_order_id")
    def _compute_activation_code(self):
        for rec in self:
            if rec.code_order_id:
                activation_code_id = self.env["gift.shop.activation.code"].search(
                    [("ygg_record_id", "=", int(rec.code_order_id))], limit=1
                )
                if activation_code_id:
                    rec.activation_code_id = activation_code_id.id
                else:
                    rec.activation_code_id = False
            else:
                rec.activation_code_id = False

    def _order_validation_check(self):
        """
        Validates gift shop orders to ensure data integrity and proper configuration.
        """
        # Check if retailer_id is missing
        if not self.order_lines.mapped("retailer_id"):
            raise UserError(_("Oops! It looks like the order is missing a retailer."))

        # Check if entries already exist
        if self.mapped("move_ids"):
            raise UserError(_("An entry already exists for this record."))

        # Ensure all orders belong to the same company and match the current user's company
        order_companies = self.mapped("company_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(
                _(
                    "All orders must belong to the same company, and the company must match "
                    "the current user's company."
                )
            )

        # Validate corporate categories for required account configurations
        corporate_categories = self.mapped("corporate_categ_id")
        for category in corporate_categories:
            if not category or not all(
                [
                    category.discount_account_id,
                    category.property_account_income_id,
                    category.property_account_expense_id,
                ]
            ):
                raise UserError(
                    _(
                        "Some corporate categories are missing required accounts or need proper configuration."
                    )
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

    def get_second_move_lines(self, retailer_lines, decimal_places=2):
        order_company_lines = []
        ygg_currency = self.env["ygg.exchange.rate"]
        company_currency_id = self.company_id.currency_id
        amount_in_corporate_currency, amount_in_company_currency = 0, 0
        discount_in_corporate_currency, discount_in_company_currency = 0, 0
        corporate_currency_id = self.corporate_id.base_currency_id
        discount = sum(retailer_lines.mapped("discount_amount_in_base_currency"))
        for line in retailer_lines:
            rate_in_corp = ygg_currency.get_ygg_exchange_rate(
                line.currency_id.id, corporate_currency_id.id
            )
            rate_in_comp = ygg_currency.get_ygg_exchange_rate(
                line.currency_id.id, company_currency_id.id
            )
            amount_in_corporate_currency += line.base_amount * rate_in_corp
            amount_in_company_currency += line.base_amount * rate_in_comp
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
                partner_id=self.corporate_id.id,
                credit=amount_in_company_currency,
                currency_id=corporate_currency_id.id,
                amount_currency=-amount_in_corporate_currency,
                account_id=self.corporate_categ_id.property_account_income_id.id,
            )
        )
        account_type, line_name = (
            ("advance", "Advance from Customers")
            if self.corporate_id.customer_type in ["pre_paid", "special"]
            else ("receivable", "Account Receivable")
        )
        debit = round(amount_in_company_currency, decimal_places) - round(
            discount_in_company_currency, decimal_places
        )
        amount_in_currency = round(
            amount_in_corporate_currency, decimal_places
        ) - round(discount_in_corporate_currency, decimal_places)
        order_company_lines.append(
            self._create_move_line(
                credit=0.0,
                debit=debit,
                name=line_name,
                partner_id=self.corporate_id.id,
                amount_currency=amount_in_currency,
                currency_id=corporate_currency_id.id,
                account_id=self.corporate_id.get_currency_account(account_type),
            )
        )
        if discount > 0:
            order_company_lines.append(
                self._create_move_line(
                    credit=0.0,
                    name="Discount",
                    partner_id=self.corporate_id.id,
                    debit=discount_in_company_currency,
                    currency_id=corporate_currency_id.id,
                    amount_currency=discount_in_corporate_currency,
                    account_id=self.corporate_categ_id.discount_account_id.id,
                )
            )
        return order_company_lines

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
                    line.base_amount
                    * ygg_currency.get_ygg_exchange_rate(
                        line.currency_id.id, currency_id.id
                    )
                )
                amount_in_company_currency += (
                    line.base_amount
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

    def _create_entry(self, line_id=False):
        move_ids = []
        inter_company = self.is_inter_company
        account_move_obj = self.env["account.move"]
        retailer_lines = line_id if line_id else self.mapped("order_lines")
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
                            partner_id=self.corporate_id.id,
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
            gift_invoice_journal_id = self.company_id.gift_invoice_journal_id
            move_ids.append(
                account_move_obj.create(
                    dict(
                        move_type="entry",
                        is_ygg_entry=True,
                        line_ids=all_lines,
                        date=date_purchased,
                        partner_id=self.corporate_id.id,
                        invoice_date_due=date_purchased,
                        journal_id=gift_invoice_journal_id.id,
                        ref="%s [Recording of Sales]" % self.order_id,
                    )
                ).id
            )

        inter_company_account_id and create_inter_company_move_ids()
        if inter_company_account_id is False:
            create_non_inter_company_move_ids()

        self.create_picking()
        self.return_picking_id = False
        if line_id:
            line_id.write({"move_ids": [(6, 0, move_ids)], "state": "invoice"})
        else:
            self.write({"move_ids": [(6, 0, move_ids)], "state": "invoice"})

    def action_create_entry(self):
        if not self:
            ids = self.env.context.get("active_ids", [])
            order_ids = self.env["gift.shop.orders"].browse(ids)
        else:
            order_ids = self

        for chunk in chunks(order_ids, 100):
            for order_id in chunk:
                order_id._order_validation_check()  # NOQA
                order_id._create_entry()  # NOQA
                order_id.message_post(body="Entry Created")
            self.env.cr.commit()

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
                        "partner_id": rec.corporate_id.id,
                        "immediate_transfer": False,
                        "company_id": out_pick.company_id.id,
                    }
                )
            )
            self.env["stock.move"].sudo().create(
                {
                    "name": rec.brand_id.name,
                    "product_id": rec.brand_id.id,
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
                            "partner_id": rec.corporate_id.id,
                            "immediate_transfer": False,
                            "company_id": ret_out_pick.company_id.id,
                        }
                    )
                )
                self.env["stock.move"].sudo().create(
                    {
                        "name": rec.brand_id.name,
                        "product_id": rec.brand_id.id,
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

    def action_reset(self):
        order_companies = self.mapped("company_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(_("Order company should match the current user's company."))

        for move_id in self.move_ids:
            move_id.button_draft()
            move_id.button_cancel()
            self.create_return()

        self.write({"state": "pending", "move_ids": False})
