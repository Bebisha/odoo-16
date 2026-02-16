from odoo import api, fields, models

class AccountMove(models.Model):
    _inherit = "account.move"

    hide_bool = fields.Boolean()


class AccountAccount(models.Model):
    _inherit = "account.account"

    @api.model
    def create(self, vals):
        account = super(AccountAccount, self).create(vals)
        if vals.get('account_type') in ('income','expense_direct_cost','income_other','expense','expense_depreciation'):
            if not self._context.get('creating_journal_entry'):
                journal_entry = self.env['account.move'].with_context(creating_journal_entry=True).create({
                    'move_type': 'entry',
                    'hide_bool':True,
                    'date': fields.Date.today(),
                    'line_ids': [(0, 0, {
                        'account_id': account.id,
                        'name': 'Initial Balance',
                        'debit': 0.0,
                        'credit': 0.0,
                    })],
                })

        return account

