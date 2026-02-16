from odoo import fields, models, api, _
from odoo.exceptions import UserError

from ...core.utils import convert_to_user_timezone, chunks


class GiftShopOrderLine(models.Model):
    _name = "gift.shop.order.line"
    _description = "Gift Shop Lines"
    _rec_name = "code_order_id"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    amount = fields.Monetary("Amount")
    discount_fixed = fields.Float("Discount Fixed")
    brand_id = fields.Many2one("product.product", "Brand")
    retailer_id = fields.Many2one(related="brand_id.retailer_id")
    currency_id = fields.Many2one("res.currency", "Currency")
    company_id = fields.Many2one(
        "res.company", string="Company", related="code_order_id.company_id"
    )
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    sold_on = fields.Datetime('Sold On')
    commission_value = fields.Float("Commission Value")
    comm_calculated = fields.Boolean("Commission Calculated")
    code_order_id = fields.Many2one("gift.shop.orders", string="Order")
    corporate_id = fields.Many2one("res.partner", string="Corporate")
    status = fields.Selection(
        [
            ("created", "Created"),
            ("utilised", "Utilised"),
            ("accepted", "Accepted"),
            ("paid", "Paid"),
            ("expired", "Expired"),
            ("cancelled", "Cancelled"),
        ]
    )
    shop_gift_ids = fields.Many2many(
        "gift.shop.gifts", string="Gift Shop Gifts", compute="compute_gifts"
    )
    invoicing_type = fields.Selection(
        [
            ("gift_activation", "Activation-based Invoicing"),
            ("gift_creation", "Issuance-based Invoicing"),
        ],
        string="Invoicing Type",
    )
    order_no = fields.Char("Order ID", related="code_order_id.order_id")
    reference_id = fields.Char("Reference Id")
    is_intercompany = fields.Boolean(
        compute="_compute_is_intercompany", string="Is Intercompany", store=True
    )
    move_ids = fields.Many2many("account.move", string="Move")
    discount_amount_in_base_currency = fields.Float("Base Discount")
    base_amount = fields.Float("Base Amount")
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
        store=True,
    )
    expiry_date = fields.Datetime('Expiry Date')
    cancelled_on = fields.Datetime('Cancelled On')
    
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

    @api.depends("corporate_id.company_id", "retailer_id.company_id")
    def _compute_is_intercompany(self):
        for record in self:
            record.is_intercompany = (
                record.corporate_id.company_id != record.retailer_id.company_id
            )

    @api.depends("code_order_id")
    def compute_gifts(self):
        for rec in self:
            shop_gifts_ids = (
                self.env["gift.shop.gifts"]
                .search([("activation_code", "=", rec.ygg_record_id)])
                .filtered(lambda x: not x.brand_id.is_generic)
            )
            gifts_ids = shop_gifts_ids.ids
            rec.shop_gift_ids = [(6, 0, gifts_ids)]

    def action_open_order(self):
        """
        This method opens the form view of 'gift.shop.orders'
        with the related record (code_order_id).
        """
        self.ensure_one()
        return {
            "name": "Gift Shop Order",
            "type": "ir.actions.act_window",
            "res_model": "gift.shop.orders",
            "res_id": self.code_order_id.id,
            "view_mode": "form",
            "view_type": "form",
            "target": "current",
        }

    def _order_validation_check(self):
        """
        Validates gift shop orders to ensure data integrity and proper configuration.
        """
        # Check if retailer_id is missing
        if not self.mapped("retailer_id"):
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
        corporate_categories = self.mapped("code_order_id").mapped("corporate_categ_id")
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

    def action_create_entry(self):
        """
        Creates entries for gift shop order lines, validating orders and posting messages.
        Processes orders in chunks for performance optimization.
        """
        order_ids = self or self.env["gift.shop.order.line"].browse(
            self.env.context.get("active_ids", [])
        )

        for chunk in chunks(order_ids, 100):  # Process in chunks of 100
            for order in chunk:
                order._order_validation_check()  # Perform order validation
                order.code_order_id._create_entry(
                    line_id=order
                )  # Create the corresponding entry
                order.message_post(body="Entry Created")  # Post a log message
            self.env.cr.commit()  # Commit after processing each chunk

    def action_post_entries(self):
        # Retrieve the gift shop orders based on active IDs from the context
        order_records = self.env["gift.shop.order.line"].browse(
            self.env.context.get("active_ids", [])
        )
        for order in order_records:
            # Filter move records that are in the "draft" state
            draft_moves = order.move_ids.filtered(lambda move: move.state == "draft")
            for move in draft_moves:
                # Post each draft move
                move.action_post()
            # Update the order state to "entry_posted" if any draft moves were processed
            if draft_moves:
                order.state = "entry_posted"

    def action_reset(self):
        order_companies = self.mapped("company_id")
        if len(order_companies) > 1 or order_companies != self.env.company:
            raise UserError(_("Order company should match the current user's company."))

        for move_id in self.move_ids:
            move_id.button_draft()
            move_id.button_cancel()
            # self.create_return()

        self.write({"state": "pending", "move_ids": False})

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


# I have no idea what is this class for
class GiftShopGifts(models.Model):
    _name = "gift.shop.gifts"
    _description = "Gift Shop Gifts"
    _rec_name = "ygg_record_id"

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    amount = fields.Monetary("Amount")
    status = fields.Selection(
        [
            ("accepted", "Accepted"),
            ("expired", "Expired"),
            ("redeemed", "Redeemed"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        copy=False,
    )
    brand_id = fields.Many2one("product.product", string="Brand")
    corporate_id = fields.Many2one("res.partner", string="Corporate")
    currency_id = fields.Many2one("res.currency", string="Currency")
    commission_value = fields.Float("Commission Value")
    discount_fixed = fields.Float("Discount Fixed")
    sold_on = fields.Date("Sold On")
    redeemed_on = fields.Date("Redeemed On")
    swapped_date = fields.Date("Swapped Date")
    retailer_id = fields.Many2one(related="brand_id.retailer_id")
    activation_code = fields.Integer("Activation Code")
