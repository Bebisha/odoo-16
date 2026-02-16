# -*- coding: utf-8 -*-
from datetime import date

from odoo import fields, models, api, _


class StockPicking(models.Model):
    _inherit = "stock.picking"

    asset_transfer_id = fields.Many2one('asset.transfer')

    def post_message(self, picking_type_id, from_company_id,to_company_id, asset):

        if picking_type_id == 'outgoing':
            body = _('Asset: %s is transferred to %s', asset, to_company_id)
            self.message_post(body=body)
        elif picking_type_id == 'incoming':
            body = _('Asset: %s is transferred from %s', asset, from_company_id)
            self.message_post(body=body)
