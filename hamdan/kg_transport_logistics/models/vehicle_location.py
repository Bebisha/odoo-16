# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class VehicleLocation(models.Model):
    _name = 'vehicle.location'

    name = fields.Char('Name')
    location_id = fields.Many2one('stock.location', 'Location')

