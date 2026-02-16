from odoo import fields, models, api, _
from dateutil.relativedelta import relativedelta
from datetime import date
from odoo.exceptions import UserError, ValidationError


class TourPackage(models.Model):
    _name = "tour.package"
    _description = "Travel management Tour Package details"

    name = fields.Char(string='Name',required=True)
    customer_id = fields.Many2one('res.partner', string='Customer', required=True)
    quotation_date = fields.Date(string='Quotation Date', default=fields.Date.today())
    source_location = fields.Many2one('res.country', string='Source location')
    destination_location = fields.Many2one('res.country', string='Destination location')
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    number_of_travellers = fields.Integer(string='Number of Travellers')
    facilities_ids = fields.Many2many('vehicle.charges.facilities', string="Facilities")
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed')], string='State',
                             default='draft')
    vehicle_type_id = fields.Many2one('service.types', string="Vehicle Type")
    vehicle_list_id = fields.Many2one('configuration.vehicle', string="Vehicle List" )
    estimated_ids = fields.One2many('vehicle.charge', 'estimated_id', string="Estimated")
    total = fields.Float(string='Total', compute="_compute_total")

    @api.depends('estimated_ids.subtotal')
    def _compute_total(self):
        for rec in self:
            rec.total = sum(line.subtotal for line in rec.estimated_ids)

    @api.constrains('start_date', 'end_date', 'vehicle_list_id')
    def _check_available_dates(self):
        for rec in self:
            if rec.vehicle_list_id:
                overlapping_packages = self.search([
                    ('vehicle_list_id', '=', rec.vehicle_list_id.id),
                    ('start_date', '<=', rec.end_date),
                    ('end_date', '>=', rec.start_date),
                    ('id', '!=', rec.id)
                ])
                if overlapping_packages:
                    raise ValidationError(_('Vehicle not available on selected dates!!!'))

    @api.onchange('number_of_travellers')
    def _onchange_vehicle_list(self):
        for rec in self:
            if rec.number_of_travellers:
                return {'domain': {'vehicle_list_id': [('number_of_seats', '>=', rec.number_of_travellers)]}}
            else:
                return {'domain': {'vehicle_list_id': []}}

    @api.onchange('facilities_ids')
    def _onchange_vehicles_list(self):
        for rec in self:
            if rec.facilities_ids:
                return {'domain': {'vehicle_list_id': [('facilities_ids', '=', rec.facilities_ids.name)]}}
            else:
                return {'domain': {'vehicle_list_id': []}}