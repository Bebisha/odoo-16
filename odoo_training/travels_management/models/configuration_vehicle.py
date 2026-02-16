from odoo import fields, models, api


class ConfigurationVehicle(models.Model):
    _name = "configuration.vehicle"
    _description = "Travel management Vehicle details"



    registration_no = fields.Char(string='Registration NO :')
    vehicle_type = fields.Selection([('bus', 'Bus'), ('traveller', 'Traveller'), ('van', 'Van'), ('other', 'Other')],
                                    string='Vehicle Type')
    name = fields.Char(string='Name', compute='_compute_name', readonly=True , default="")
    number_of_seats = fields.Integer(string='Number of Seats', default="1")
    service_types_ids = fields.One2many('travel.management', 'service_types_id', string="Service Types")
    vehicle_types_ids = fields.One2many('vehicle.charge', 'vehicle_types_id', string="Vehicle Types")
    facilities_ids = fields.Many2many('vehicle.charges.facilities', string="Facilities")

    _sql_constraints = [
        ('unique_registration_no', 'unique (registration_no)', "Registration Number already exists !")
    ]

    @api.depends('registration_no', 'vehicle_type')
    def _compute_name(self):
        for rec in self:
            rec.name = f'{rec.registration_no} {rec.vehicle_type}'

