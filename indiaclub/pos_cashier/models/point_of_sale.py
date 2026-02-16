# -*- coding: utf-8 -*-
# This module and its content is copyright of Technaureus Info Solutions Pvt. Ltd.
# - © Technaureus Info Solutions Pvt. Ltd 2022. All rights reserved.

from odoo import api, fields, models, _
from odoo.http import request


class PosOrder(models.Model):
    _inherit = "pos.order"

    salesperson = fields.Char("Salesperson", readonly=True)

    @api.model
    def get_salesperson(self, salesperson, config_id, pos_session_id):
        global salesmandetails
        global configuration_id
        salesmandetails = salesperson
        configuration_id = config_id

        pos_session = self.env['pos.session'].browse(int(pos_session_id))
        pos_session.update({
            "salesperson_id": salesmandetails['id']
        })

    @api.model
    def _order_fields(self, ui_order):
        order_fields = super(PosOrder, self)._order_fields(ui_order)
        session = self.env['pos.session'].browse(order_fields['session_id'])
        config_id = self.env['pos.config'].browse(session.config_id.id)
        user = self.env['res.users'].browse(order_fields['user_id'])

        if config_id.module_pos_hr:
            if 'salesmandetails' in globals():
                order_fields['salesperson'] = session.salesperson_id.name
            else:
                order_fields['salesperson'] = user.name
        else:
            order_fields['salesperson'] = user.name
        return order_fields
