from odoo import _, api, fields, models
from odoo.tools.misc import format_date

from odoo.exceptions import ValidationError, UserError
from werkzeug import urls
from odoo.addons.payment import utils as payment_utils




class SaleOrder(models.Model):
    _inherit = 'sale.order'

    booking_id = fields.Many2one('member.approval', 'Booking ')
    is_penality = fields.Boolean(default=False,copy=False)
    is_penality_paid= fields.Boolean(default=False,copy=False)
