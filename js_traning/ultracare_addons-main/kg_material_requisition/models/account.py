from odoo import models, fields, api, _
from datetime import datetime
from odoo.exceptions import ValidationError, UserError

class Invoice(models.Model):
    _inherit = 'account.move'

    picking_id = fields.Many2one('stock.picking')