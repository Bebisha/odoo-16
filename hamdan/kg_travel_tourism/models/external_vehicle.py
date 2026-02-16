# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.addons.fleet.models.fleet_vehicle_model import FUEL_TYPES

MODEL_FIELDS_TO_VEHICLE = {
    'model_year': 'model_year',
    'color': 'color', 'seats': 'seats',
    'default_fuel_type': 'fuel_type',
    'category_id': 'category_id',
}


class ExternalVehicle(models.Model):
    _name = 'external.vehicle'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name"
    _description = "External Vehicle"

    name = fields.Char(string='Name', copy=False, required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    owner_id = fields.Many2one('res.partner', string='Owner')
    active = fields.Boolean('Active', default=True)
    code = fields.Char("Code", required=True, copy=False)
    country_id = fields.Many2one('res.country', string="Country")
    rent_ok = fields.Boolean('Can be rented', default=False)
    is_available = fields.Boolean('Available', default=False)
    description = fields.Html("Vehicle Description")
    license_plate = fields.Char(tracking=True,
                                help='License plate number of the vehicle (i = plate number for a car)')
    model_id = fields.Many2one('fleet.vehicle.model', 'Model',
                               tracking=True, required=True)
    brand_id = fields.Many2one('fleet.vehicle.model.brand', 'Brand', related="model_id.brand_id", store=True,
                               readonly=False)
    model_year = fields.Char('Model Year', help='Year of the model', compute='_compute_model_fields', store=True,
                             readonly=False)
    seats = fields.Integer('Seats Number', help='Number of seats of the vehicle', compute='_compute_model_fields',
                           store=True, readonly=False)
    fuel_type = fields.Selection(FUEL_TYPES, 'Fuel Type', compute='_compute_model_fields', store=True, readonly=False)

    image_128 = fields.Image("Image")
    car_value = fields.Float(string="Catalog Value (VAT Incl.)")
    vin_sn = fields.Char('Chassis Number', help='Unique number written on the vehicle motor (VIN/SN number)',
                         copy=False)
    category_id = fields.Many2one('fleet.vehicle.model.category', 'Category', compute='_compute_model_fields',
                                  store=True, readonly=False)
    vehicle_type = fields.Selection(related='model_id.vehicle_type')
    odometer = fields.Float(string='Last Odometer',
                            help='Odometer measure of the vehicle at the moment of this log')
    color = fields.Char(help='Color of the vehicle', compute='_compute_model_fields', store=True, readonly=False)
    attachment_ids = fields.Many2many('ir.attachment', string='Mulqia')

    odometer_unit = fields.Selection([
        ('kilometers', 'km'),
        ('miles', 'mi')
    ], 'Odometer Unit', default='kilometers', required=True)

    # log_drivers = fields.One2many('fleet.vehicle.assignation.log', 'vehicle_id', string='Assignment Logs')

    @api.depends('model_id')
    def _compute_model_fields(self):
        '''
        Copies all the related fields from the model to the vehicle
        '''
        model_values = dict()
        for vehicle in self.filtered('model_id'):
            if vehicle.model_id.id in model_values:
                write_vals = model_values[vehicle.model_id.id]
            else:
                # copy if value is truthy
                write_vals = {MODEL_FIELDS_TO_VEHICLE[key]: vehicle.model_id[key] for key in MODEL_FIELDS_TO_VEHICLE \
                              if vehicle.model_id[key]}
                model_values[vehicle.model_id.id] = write_vals
            vehicle.update(write_vals)
