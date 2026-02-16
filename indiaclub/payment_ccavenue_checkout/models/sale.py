# -*- coding: utf-8 -*
from odoo import models
import logging
_logger = logging.getLogger(__name__)

class SaleOrderCustom(models.Model):
    _inherit = 'sale.order'

    def fetch_ccavenue_payment_status(self):
        for sale in self:
            if sale.state in ['draft','sent','done']:
               transaction = self.env['payment.transaction'].sudo().search(['|',('reference', '=', sale.name),('reference', 'ilike', sale.name + '-'),('state', '!=', 'cancel')])
               for rec in transaction:
                   rec.check_ccavenue_status_check_new()
