from odoo import api, fields, models, _


class IntercompanyAccounting(models.Model):
    _name = "intercompany.accounting"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Intercompany Accounting"

    name = fields.Char("Name", required=True, tracking=True)
    order_company_id = fields.Many2one(
        "res.company", string="Order Company", required=True, tracking=True
    )
    secondary_company_id = fields.Many2one(
        "res.company", string="Secondary Company", required=True, tracking=True
    )
    credit_account_id = fields.Many2one(
        "account.account", string="Credit Account", required=True, tracking=True
    )
    debit_account_id = fields.Many2one(
        "account.account", string="Debit Account", required=True, tracking=True
    )
    order_journal_id = fields.Many2one(
        "account.journal", string="Order Journal", required=True, tracking=True
    )
    secondary_journal_id = fields.Many2one(
        "account.journal", string="Secondary Journal", required=True, tracking=True
    )
