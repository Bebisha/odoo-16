from odoo import api, fields, models, _
import logging
logger = logging.getLogger(__name__)


class PgImport(models.Model):
    _name = 'pg.import'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Payment gateway Import'
    _rec_name = 'payment_reference'

    payment_reference = fields.Char("Payment Reference", required=True)
    order_id = fields.Char("Order ID", required=True)
    settlement_id = fields.Char("Settlement ID", required=True)
    gateway_charge = fields.Float("Gateway Charge", required=True)
    vat_amount = fields.Float("VAT Amount", required=True)
    receivable_amount = fields.Float("Receivable Amount", required=True)
