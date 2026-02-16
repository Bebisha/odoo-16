from odoo import _, api, fields, models
class AccountMove(models.Model):
    _inherit = 'account.move'

    def lines(self, data):
        payment = self.env['account.payment']
        pay = []
        for account_line in data:
            payment = self.env['account.payment'].search([])
            for p in payment:
                if account_line.id in p.reconciled_invoice_ids.ids:
                    pay.append(p)
        return pay

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    def rev_lines(self, data):
        rev_product = self.move_id.reversed_entry_id.invoice_line_ids.filtered(lambda x:x.product_id.id==data.id)

        return rev_product