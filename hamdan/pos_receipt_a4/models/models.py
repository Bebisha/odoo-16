# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools, _


class PosConfig(models.Model):
    _inherit = 'pos.order'

    @api.model
    def create_invoice_order(self, args):
        order = self.env['pos.order'].search([('pos_reference', '=', args)])
        order.action_pos_order_invoice()
        return order.account_move.id
