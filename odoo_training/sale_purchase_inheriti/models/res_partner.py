from odoo import models, fields, api, _
from odoo.exceptions import ValidationError,UserError


class ResPartner(models.Model):
    _inherit = "res.partner"

    active_credit_limit = fields.Boolean(string='Active Credit Limit')
    warning_amount = fields.Float(string='Warning Amount')
    blocking_amount = fields.Float(string='Blocking Amount')
    due_amount = fields.Float(string='due_amount')

    #

