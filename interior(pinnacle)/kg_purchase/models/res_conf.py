# -*- coding: utf-8 -*-
import logging
from odoo import fields, models, api, _

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    purchase_amount = fields.Float(string='Amount   <= ')

    def get_values(self):
        """ supering get value function to get the purchase amount """
        res = super(ResConfigSettings, self).get_values()
        try:
            purchase_amount = float(
                self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
            res.update({
                'purchase_amount': purchase_amount,
            })
        except Exception as e:
            _logger.exception(e)
        return res

    def set_values(self):
        """ supering get value function to set the purchase amount """
        res = super(ResConfigSettings, self).set_values()
        try:
            self.env['ir.config_parameter'].sudo().set_param('kg_purchase.purchase_amount', self.purchase_amount or 0.0)
        except Exception as e:
            _logger.exception("Error setting purchase amount: %s", e)
        return res


