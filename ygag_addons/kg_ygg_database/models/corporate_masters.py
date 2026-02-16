from odoo import api, fields, models, _


class YggBusinessLevelCategory(models.Model):
    _name = "ygg.business.level.category"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _description = "Business Level Category"

    name = fields.Char("Name", required=True)
    ygg_record_id = fields.Integer("Record ID", copy=False)
    date_added = fields.Datetime("Added Date")
    date_modified = fields.Datetime("Modified Date")
    db_name = fields.Char("Database name")


class YggCorporateSubCategory(models.Model):
    _name = "ygg.business.level.subcategory"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _description = "Business Level SubCategory"

    name = fields.Char("Name", required=True)
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    date_added = fields.Datetime("Added Date")
    date_modified = fields.Datetime("Modified Date")
    business_level_categ_id = fields.Many2one(
        "ygg.business.level.category", string="Business Level Category"
    )
    db_name = fields.Char("Database name")


class YggCorporateCategory(models.Model):
    _name = "ygg.corporate.category"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _description = "Corporate Category"

    name = fields.Char("Name", required=True)
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    date_added = fields.Datetime("Date Added")
    date_modified = fields.Datetime("Modified On")
    business_level_subcateg_id = fields.Many2one(
        "ygg.business.level.subcategory", string="Business Level SubCategory"
    )
    db_name = fields.Char("Database name")
    property_account_income_id = fields.Many2one(
        "account.account",
        company_dependent=True,
        string="Income Account",
    )
    property_account_expense_id = fields.Many2one(
        "account.account",
        company_dependent=True,
        string="Expense Account",
    )
    discount_account_id = fields.Many2one(
        "account.account", company_dependent=True, string="Discount Account"
    )

    @api.onchange(
        "property_account_income_id",
        "property_account_expense_id",
        "discount_account_id",
    )
    def _onchange_property_account_income_id(self):
        if self.env.company:
            return {
                "domain": {
                    "property_account_income_id": [
                        ("account_type", "in", ["income", "income_other"]),
                        ("company_id", "=", self.env.company.id),
                    ],
                    "property_account_expense_id": [
                        ("account_type", "=", "expense_direct_cost"),
                        ("company_id", "=", self.env.company.id),
                    ],
                    "discount_account_id": [("company_id", "=", self.env.company.id)],
                }
            }
