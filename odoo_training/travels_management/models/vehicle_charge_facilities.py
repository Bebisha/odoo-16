from odoo import fields, models, api


class VehicleFacilities(models.Model):
    _name = "vehicle.charges.facilities"
    _description = "Facilities Vehicle charges details"

    name = fields.Char(string='Title',required=True)