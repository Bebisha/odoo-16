from odoo import api, fields, models, _


class AccountJournal(models.Model):
    _inherit = "account.journal"

    is_petty_cash = fields.Boolean('Is Petty Cash Journal')

