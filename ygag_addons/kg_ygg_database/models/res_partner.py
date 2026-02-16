import logging
import time

from odoo import api, fields, models, _
from odoo.exceptions import UserError, AccessError

logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"
    _rec_name = "display_name"

    parent_customer_id = fields.Many2one(
        "res.partner", string="Parent Customer", domain="[('customer_rank', '>', 0)]"
    )
    display_name = fields.Char(string="Display Name", compute="compute_display_name")
    created_on = fields.Datetime("Date Added")
    alternate_name = fields.Char(string="Alternate Name")
    selling_rate = fields.Monetary("Selling Rate")
    buying_rate = fields.Monetary("Buying Rate")
    unique_id = fields.Char("Unique ID")
    region = fields.Char("Region ID")
    inventory_category = fields.Selection(
        [
            ("issuance", "Issuance"),
            ("redemption", "Redemption Basis"),
            ("sold", "Sold Basis"),
        ],
        string="Inventory Category",
    )
    new_retailer = fields.Boolean(string="New Retailer", default=False)
    db_name = fields.Char("Database name")
    ygg_record_id = fields.Char("YGG Record ID", copy=False)
    topup_account_id = fields.Many2one("account.account", string="Topup Account")
    taxable_account_id = fields.Many2one("account.account", string="Taxable Account")
    nontaxable_account_id = fields.Many2one(
        "account.account", string="Non-Taxable Account"
    )
    corporate_region_id = fields.Many2one("ygg.corporate.region", string="Region")
    business_level_categ_id = fields.Many2one(
        "ygg.business.level.category", string="Business Level Category"
    )
    business_level_subcateg_id = fields.Many2one(
        "ygg.business.level.subcategory", string="Business Level SubCategory"
    )
    corporate_categ_id = fields.Many2one(
        "ygg.corporate.category", string="Corporate Category"
    )
    commission_fixed = fields.Float("Fixed Commission")
    commission_percentage = fields.Float("Commission %")
    contact_code = fields.Char("Code")
    has_discount = fields.Boolean("Discount")
    base_currency_id = fields.Many2one("res.currency", string="Base Currency")
    customer_type = fields.Selection(
        [("pre_paid", "Pre Paid"), ("post_paid", "Post Paid"), ("special", "Special")],
        "Pre Paid/Post Paid",
    )

    api_preset = fields.Selection(
        [
            ("api", "API"),
            ("preset", "PRESET"),
        ],
        "API/PRESET",
    )
    add_commission = fields.Boolean(string="Add Commission", default=False)

    comm_revenue_type = fields.Selection(
        [
            ("discount", "Discount"),
            ("taxable", "Commission: Taxable"),
            ("nontaxable", "Commission: Non-Taxable"),
        ],
        string="Commission Revenue Type",
        default="taxable",
        required=True,
    )
    corp_discount_lines = fields.One2many("ygg.brand.discount", "corporate_id")
    adv_account_id = fields.Many2one("account.account", string="Advance Account")
    unrealised_comm_acc_id = fields.Many2one(
        "account.account", string="Unrealized Commission"
    )

    # topup
    inv_on_topup = fields.Boolean("Invoice on Topup", default=False)

    # Payment gateway
    is_gateway = fields.Boolean("Is Payment gateway", default=False)
    checkout_account_id = fields.Many2one(
        "account.account", "Checkout Account", company_dependent=True
    )
    ecom_checkout_account_id = fields.Many2one(
        "account.account", string="Ecom Checkout Account", company_dependent=True
    )
    white_checkout_account_id = fields.Many2one(
        "account.account", string="White Label Checkout Account", company_dependent=True
    )
    gateway_fee_ac_id = fields.Many2one(
        "account.account", "Gateway Fee Account", company_dependent=True
    )
    group_gift_gateway_fee_ac_id = fields.Many2one(
        "account.account", "Group Gift Gateway Fee A/c", company_dependent=True
    )
    journal_id = fields.Many2one(
        "account.journal",
        "Sales Journal",
        help="This is using while registering group gift order payment",
        company_dependent=True,
    )

    group_gift_journal_id = fields.Many2one(
        "account.journal",
        "Sales Journal",
        help="This is using while registering group gift order payment",
        company_dependent=True,
    )
    advance_checkout_ac_id = fields.Many2one(
        "account.account", "Advance Checkout Account", company_dependent=True
    )
    gf_payment_vat_input_ac = fields.Many2one(
        "account.account", "Payment Vat Input", company_dependent=True
    )
    tax_account_id = fields.Many2one(
        "account.account", "Vat Input", company_dependent=True
    )
    tax_output_account_id = fields.Many2one(
        "account.account", "Vat Output", company_dependent=True
    )

    # ECOM
    normal_gift_sale_acc_id = fields.Many2one(
        "account.account", "Normal Gift Sale A/c", company_dependent=True
    )
    white_label_sale_acc_id = fields.Many2one(
        "account.account", "White Label Sale A/c", company_dependent=True
    )
    normal_gift_adv_acc_id = fields.Many2one(
        "account.account", "Normal Gift Advance", company_dependent=True
    )
    white_label_adv_acc_id = fields.Many2one(
        "account.account", "White Label Advance", company_dependent=True
    )
    payment_vat_input_ac = fields.Many2one(
        "account.account", "Vat Input", company_dependent=True
    )
    payment_vat_output_ac = fields.Many2one(
        "account.account", "Vat Output", company_dependent=True
    )

    white_gateway_fee_ac_id = fields.Many2one(
        "account.account", "White Label Gateway Fee Account", company_dependent=True
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        index=True,
        compute="_compute_company_id",
        readonly=False,
        store=True,
    )
    supplier_rank = fields.Integer(default=0, copy=False, tracking=True)
    customer_rank = fields.Integer(default=0, copy=False, tracking=True)

    _sql_constraints = [
        ('contact_code_partner_uniq', 'unique (contact_code)', "The code of the Corporate or Merchant must be unique !")
    ]

    def remove_duplicates(self):
        # Find all duplicate contact_codes
        query = """
        SELECT contact_code, MIN(id) as keep_id
          FROM res_partner
         WHERE contact_code IS NOT NULL
         GROUP BY contact_code
        HAVING COUNT(*) > 1
        """
        self.env.cr.execute(query)
        duplicates = self.env.cr.fetchall()

        for contact_code, keep_id in duplicates:
            # Delete all duplicates except the one with 'customer_type' set
            records = self.search([('contact_code', '=', contact_code)])
            customer_type_records = records.filtered(lambda r: r.customer_type)

    white_gateway_fee_ac_id = fields.Many2one(
        "account.account", "White Label Gateway Fee Account", company_dependent=True
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        index=True,
        compute="_compute_company_id",
        readonly=False,
        store=True,
    )
    supplier_rank = fields.Integer(default=0, copy=False, tracking=True)
    customer_rank = fields.Integer(default=0, copy=False, tracking=True)

    _sql_constraints = [
        ('contact_code_partner_uniq', 'unique (contact_code)', "The code of the Corporate or Merchant must be unique !")
    ]

    def remove_duplicates(self):
        # Find all duplicate contact_codes
        query = """
        SELECT contact_code, MIN(id) as keep_id
          FROM res_partner
         WHERE contact_code IS NOT NULL
         GROUP BY contact_code
        HAVING COUNT(*) > 1 
        """
        self.env.cr.execute(query)
        duplicates = self.env.cr.fetchall()

        for contact_code, keep_id in duplicates:
            # Delete all duplicates except the one with 'customer_type' set
            records = self.search([('contact_code', '=', contact_code)])
            customer_type_records = records.filtered(lambda r: r.customer_type)

            if customer_type_records:
                keep_id = customer_type_records.id
            else:
                keep_id = records[0].id


            to_delete = records.filtered(lambda r: r.id != keep_id)
            to_delete.action_archive()

    @api.depends("corporate_region_id")
    def _compute_company_id(self):
        for record in self:
            record.company_id = record.corporate_region_id.company_id.id

    @api.depends("name", "customer_type", "contact_code")
    def compute_display_name(self):
        start = time.monotonic()
        for rec in self:
            if rec.contact_code and rec.customer_type:
                if rec.customer_type == "pre_paid":
                    customer_type = "Pre-Paid"
                elif rec.customer_type == "special":
                    customer_type = "Special"
                else:
                    customer_type = "Post-Paid"
                rec.display_name = (
                    "[" + str(rec.contact_code) + "/" + customer_type + "]" + rec.name
                )
            elif rec.contact_code and not rec.customer_type:
                rec.display_name = "[" + str(rec.contact_code) + "]" + rec.name
            elif rec.customer_type and not rec.contact_code:
                if rec.customer_type == "pre_paid":
                    customer_type = "Pre-Paid"
                elif rec.customer_type == "special":
                    customer_type = "Special"
                else:
                    customer_type = "Post-Paid"
                rec.display_name = "[" + customer_type + "]" + rec.name
            else:
                rec.display_name = rec.name
        stop = time.monotonic()
        duration = stop - start
        logger.info(f"compute_display_name completed in {duration:.3f} seconds")

    @api.depends("name", "customer_type", "contact_code")
    def name_get(self):
        result = super(ResPartner, self).name_get()
        res = []
        for rec in self:
            if rec.contact_code and rec.customer_type:
                if rec.customer_type == "pre_paid":
                    customer_type = "Pre-Paid"
                elif rec.customer_type == "special":
                    customer_type = "Special"
                else:
                    customer_type = "Post-Paid"
                res.append((rec.id, f"[{rec.contact_code}/{customer_type}]-{rec.name}"))
            elif rec.contact_code and not rec.customer_type:
                res.append((rec.id, f"[{rec.contact_code}]-{rec.name}"))
            elif rec.customer_type and not rec.contact_code:
                if rec.customer_type == "pre_paid":
                    customer_type = "Pre-Paid"
                elif rec.customer_type == "special":
                    customer_type = "Special"
                else:
                    customer_type = "Post-Paid"
                res.append((rec.id, f"[{customer_type}]-{rec.name}"))
            else:
                res.append((rec.id, rec.name))
        return res or result

    @api.model
    def _name_search(
        self, name="", args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        domain = ["|", ("name", operator, name), ("contact_code", "=", name)]
        if args:
            args += domain
        else:
            args = domain
        return super()._name_search(
            name=name,
            args=args,
            operator=operator,
            limit=limit,
            name_get_uid=name_get_uid,
        )

    @api.model
    def create(self, vals):
        if vals.get("base_currency_id"):
            cur_obj = self.env["res.currency"].browse(vals["base_currency_id"])
            vals["property_account_receivable_id"] = cur_obj.account_receivable_id.id
            vals["property_account_payable_id"] = cur_obj.account_payable_id.id
            vals["adv_account_id"] = cur_obj.advance_account_id.id
        res = super(ResPartner, self).create(vals)
        return res

    def update_receivable_account(self):
        partners = self.env["res.partner"].browse(self.env.context.get("active_ids"))
        for p in partners:
            if (
                not p.base_currency_id.account_receivable_id
                and p.base_currency_id.account_payable_id
            ):
                raise UserError("No receivable account in corporate base currency!")
            if p.supplier_rank > p.customer_rank:
                adv_account = p.get_currency_account("supplier_advance")
            else:
                adv_account = p.get_currency_account("advance")
            p.write(
                {
                    "property_account_receivable_id": p.get_currency_account(
                        "receivable"
                    ),
                    "property_account_payable_id": p.get_currency_account("payable"),
                    "adv_account_id": adv_account,
                }
            )

    @api.constrains("customer_type", "inv_on_topup")
    def check_inv_on_topup(self):
        if self.customer_type == "special":
            if not self.inv_on_topup:
                raise UserError(
                    "Special customer should have invoice on topup mandatory."
                )

    @api.onchange('customer_rank','supplier_rank')
    def _onchange_of_ranks(self):
        if 0 not in [self.customer_rank, self.supplier_rank]:
            raise UserError (_("Either Customer Rank or Supplier Rank must be 0"))

    @api.onchange("customer_type")
    def onchange_customer_type(self):
        if self.customer_type == "special":
            self.inv_on_topup = True

    @api.onchange("base_currency_id")
    def onchange_base_currency(self):
        if self.base_currency_id:
            self.property_account_receivable_id = self.get_currency_account(
                "receivable"
            )
            self.property_account_payable_id = self.get_currency_account("payable")
            if self.supplier_rank > self.customer_rank:
                self.adv_account_id = self.get_currency_account("supplier_advance")
            else:
                self.adv_account_id = self.get_currency_account("advance")

    def get_currency_account(self, account_name):
        if account_name == "clearing":
            return self.base_currency_id.payable_clearing_acc_id.id
        elif account_name == "advance":
            return self.base_currency_id.advance_account_id.id
        elif account_name == "supplier_advance":
            return self.base_currency_id.supp_advance_account_id.id
        elif account_name == "unrealised":
            return self.base_currency_id.unrealised_comm_acc_id.id
        elif account_name == "deferred":
            return self.base_currency_id.deferred_receivable_acc_id.id
        elif account_name == "receivable":
            return self.base_currency_id.account_receivable_id.id
        elif account_name == "payable":
            return self.base_currency_id.account_payable_id.id
        elif account_name == "discount":
            return self.base_currency_id.discount_account_id.id
        elif account_name == "taxable":
            return self.base_currency_id.taxable_account_id.id
        elif account_name == "non_taxable":
            return self.base_currency_id.nontaxable_account_id.id
        elif account_name == "vat_input":
            return self.base_currency_id.vat_input_acc_id.id
        elif account_name == "vat_output":
            return self.base_currency_id.vat_output_acc_id.id
        else:
            return False

    def write(self, vals):
        start = time.monotonic()
        # if (
        #     "corporate_region_id" in vals
        #     and vals["corporate_region_id"] == self.corporate_region_id.id
        # ):
        #     vals.pop("corporate_region_id")
        if (
            "corporate_categ_id" in vals
            and vals["corporate_categ_id"] == self.corporate_categ_id.id
        ):
            vals.pop("corporate_categ_id")
        if (
            "base_currency_id" in vals
            and vals["base_currency_id"] == self.base_currency_id.id
        ):
            vals.pop("base_currency_id")
        if (
            "business_level_categ_id" in vals
            and vals["business_level_categ_id"] == self.business_level_categ_id.id
        ):
            vals.pop("business_level_categ_id")
        if (
            "business_level_subcateg_id" in vals
            and vals["business_level_subcateg_id"] == self.business_level_subcateg_id.id
        ):
            vals.pop("business_level_subcateg_id")
        logger.info(f"write method invoked for {vals}")
        result = super(ResPartner, self).write(vals)
        stop = time.monotonic()
        duration = stop - start
        logger.info(f"write completed in {duration:.3f} seconds for {vals}")
        return result


class YggOrderTable(models.Model):
    _name = "ygg.order.table"
    _description = "YGG Order Table"

    partner_id = fields.Many2one(
        "res.partner", help="Get the client names", domain="[('customer_rank', '>', 0)]"
    )
    unique_id = fields.Char(related="partner_id.unique_id", help="Corporate Id")
    order_date = fields.Date("Order Date", help="Date of the Order")
    order_ref = fields.Date("Order Reference", help="Reference number")
    gift_type = fields.Char("Type of Gift/ Sales", help="Type of the Gift")
    coupon_no = fields.Char("Gift Card/ Coupon Number", help="Gift Card Number")
    coupon_value = fields.Char("Gift/ Coupon Value", help="Order Value")
    status = fields.Char("Status", help="Status of the Order")
    region = fields.Char(related="partner_id.region", string="Region of the Customer")
    sales_region = fields.Char(string="Sales Region", help="Sales Region")
    currency_rate = fields.Char(string="Currency Rate", help="Rate for Transaction")
    currency_id = fields.Many2one(
        "res.currency", string="Currency", help="Order Currency"
    )
    payment_status = fields.Many2one(
        string="Payment Status", help="Payment Status of the Order"
    )
