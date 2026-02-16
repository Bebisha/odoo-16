# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class PartnerVehicle(models.Model):
    _name = 'partner.vehicle'
    _description = 'Partner Vehicle'

    name = fields.Char('Name')
    partner_id = fields.Many2one('res.partner', "Customer")
    vehicle_num = fields.Char('Vehicle Num', required=True)
    brand_id = fields.Many2one('fleet.vehicle.model.brand')
    # odo_meter_val = fields.Float('Odometer value')
