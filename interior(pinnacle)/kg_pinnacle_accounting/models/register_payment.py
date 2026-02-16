import pytz
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError



class AccountMoveInh(models.TransientModel):
    _inherit = "account.payment.register"

    cheque_details = fields.Char()
    cheque_no = fields.Char()
    cheque_date = fields.Date()
    bill_reference = fields.Char()
    remarks = fields.Text()
    project_id = fields.Many2one(
        comodel_name='project.project',
        string='Project',
        required=False)


