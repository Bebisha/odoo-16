# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    rent_ok = fields.Boolean('Can be rented', default=False)
    is_available = fields.Boolean('Available', default=True)
    attachment_ids = fields.Many2many('ir.attachment', string='Mulqia')

