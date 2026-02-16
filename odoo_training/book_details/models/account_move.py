from odoo import models, fields, api, _


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        super(AccountMove, self).action_post()
        print('self', self)
        self.partner_id.book_details_ids.invoice_reference = self.payment_reference