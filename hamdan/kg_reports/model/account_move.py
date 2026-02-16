from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    def get_lpo(self):
        list_po = []
        if self.invoice_line_ids.mapped('purchase_line_id'):
            lpo_list = self.invoice_line_ids.mapped('purchase_line_id').mapped('order_id').mapped('name')
            lpo_date = self.invoice_line_ids.mapped('purchase_line_id').mapped('order_id')
            lp_date = False
            count = 0
            for date in lpo_date:
                count += 1
                if count == 1:
                    lp_date = date.date_order.strftime('%d-%m-%Y')
                else:
                    lp_date += ' ,' + date.date_order.strftime('%d-%m-%Y')

            lpo = ', '.join(lpo_list)

            return [{'lpo': lpo, 'date': lp_date}]
