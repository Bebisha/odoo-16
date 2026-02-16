from odoo import api, models, fields, _
from odoo.exceptions import UserError, ValidationError


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    layout_id = fields.Many2one('check.layout', 'Cheque Layout')
    cheque_date = fields.Date(string='Cheque Date')

    def print_check_report(self):
        if self.layout_id:
            return self.layout_id.report_action_id.report_action(self)
        else:
            raise UserError("Please select Cheque Layout for printing the cheque")

