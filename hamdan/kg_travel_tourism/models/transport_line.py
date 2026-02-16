# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

from dateutil import relativedelta


class TransportLine(models.Model):
    _name = 'transport.line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "enquiry_id"
    _order = "enquiry_id"
    _description = "Transport details"

    enquiry_id = fields.Many2one('sale.enquiry', string='Enquiry', help='Enquiry')
    ticket_type = fields.Selection([("air", "Air"), ("bus", "Bus"), ("rental", "Rental")], string="Transport Type",
                                   related='enquiry_id.ticket_type')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company', readonly=True)

    customer_id = fields.Many2one('res.partner', string='Passenger', help='Name of the Passengers',
                                  domain="[('is_company', '=', False)]")
    corporate_id = fields.Many2one('res.partner', string='Corporate')

    passenger_name = fields.Many2one('res.partner', string='Passenger Name', help='Name of the Passengers')
    # passenger_name = fields.Char('Passenger Name')
    enquiry_type = fields.Selection(related='enquiry_id.enquiry_type')
    passport_number = fields.Char(string="Passport Number", help='Passport number')
    passport_details = fields.Many2many('ir.attachment', string='Passport Details (Image/PDF)',
                                        help='Details of the Passport')
    ticket_class = fields.Selection(
        [("first_class", "First Class"), ("business_class", "Business Class"), ("economy_class", "Economy Class")],
        string="Ticket Class",
        default="first_class",
        tracking=True, help='Type of the ticket class')
    product_id = fields.Many2one('product.product')
    dob = fields.Date("Date Of Birth")
    extra_baggage = fields.Float("Extra Baggage(Kg.)")
    meal_plan = fields.Char(string="Meal Plan")
    seat_preference = fields.Char("Seat Preference")
    # airline_preferred = fields.Char(string='Airline Preferred')
    airline_prfd = fields.Many2one('airline', string='Airline Preferred')
    wheel_chair = fields.Boolean("Wheel Chair", default=False)
    refundable = fields.Boolean("Refundable", default=False)
    flight_type = fields.Selection([('domestic', 'Domestic'), ('inter', 'International')], string="Type Of Flight",
                                   default="domestic", )
    mode_of_travel = fields.Selection(
        [("one_way", "One Way"), ("round_trip", "Round Trip"), ('multi_city', 'Multi city')],
        string="Mode Of Travel",
        default="one_way",
        tracking=True, help='Mode Of Travel')
    location_id = fields.Many2one('travel.location', string='From Location', help='From Location')
    location_dest_id = fields.Many2one('travel.location', string='To Location', help='To location')
    number_of_passengers = fields.Integer("Number Of Passengers")
    flight_ticket_ids = fields.One2many('flight.ticket', 'enquiry_id', help='Details of flight tickets')

    civil_id = fields.Char("Civil Id")
    bus_transporter = fields.Char("Bus transporter")
    bus = fields.Many2one('bus.transporter', string="Bus")

    rent_type = fields.Selection(
        [("day", "Day"), ("month", "Month"), ("year", "Year")],
        string="Mode Of Travel",
        default="day",
        tracking=True, help='Mode Of Travel')
    vehicle_type = fields.Selection(
        [("own", "Own Vehicle"), ("external", "External Vehicle")],
        string="Vehicle Type",
        default="own",
        tracking=True, help='Type Of vehicle')
    vehicle_id = fields.Many2one('fleet.vehicle', 'Vehicle',
                                 domain=[('rent_ok', '=', True), ('is_available', '=', True)])
    ext_vehicle_id = fields.Many2one('external.vehicle', 'Vehicle',
                                     domain=[('rent_ok', '=', True), ('is_available', '=', True)])

    odoo_meter_reading_starting = fields.Float("Odoo Meter Reading Starting")
    odoo_meter_reading_ending = fields.Float("Odoo Meter Reading Ending")
    price = fields.Monetary('Price', currency_field='currency_id', help='price change based on km travelled',
                            readonly=False, copy=False)
    rent_start_date = fields.Date("Start Date")
    rent_end_date = fields.Date("End Date")
    additional_cost = fields.Monetary('Additional Cost', currency_field='currency_id',
                                      help='Additional cost')
    total_price = fields.Monetary('Total Price', compute="compute_total_price", store=True,
                                  currency_field='currency_id',
                                  help='Additional cost')
    date_of_travel = fields.Date('Date of Travel')
    to_date = fields.Date('To Date')
    from_date = fields.Date('From Date')
    travel_details = fields.One2many('multi.city.details', 'line_id', 'Travel Details')
    passenger_type = fields.Selection(selection=[('infant', 'Infant'),
                                                 ('child', 'Child'),
                                                 ('adult', 'Adult')])
    create_roundtrip_lines = fields.Boolean('Create roundtrip', default=False, copy=False)

    @api.onchange('create_roundtrip_lines')
    def onchange_create_roundtrip_lines(self):
        if self.create_roundtrip_lines:
            if self.location_id and self.location_dest_id:
                multi_city_obj = self.env['multi.city.details'].sudo()
                trip = multi_city_obj.create({
                    'travel_date': self.from_date,
                    'src_loc_id': self.location_id.id,
                    'dest_loc_id': self.location_dest_id.id,
                })
                round_trip = multi_city_obj.create({
                    'travel_date': self.to_date,
                    'src_loc_id': self.location_dest_id.id,
                    'dest_loc_id': self.location_id.id,
                })
                self['travel_details'] = [(6, 0, [trip.id, round_trip.id])]
            else:
                raise UserError('Please select To and From locations')
        else:
            if self.travel_details:
                self['travel_details'] = [(5, 0, 0)]

    # def action_round_trip(self):
    #     multi_city_obj = self.env['multi.city.details'].sudo()
    #     trip = multi_city_obj.create({
    #                          'travel_date': self.from_date,
    #                          'src_loc_id': self.location_id.id,
    #                          'dest_loc_id': self.location_dest_id.id,
    #                      })
    #     round_trip = multi_city_obj.create({
    #                          'travel_date': self.to_date,
    #                          'src_loc_id': self.location_dest_id.id,
    #                          'dest_loc_id': self.location_id.id,
    #                      })
    #     self['travel_details'] = [(6,0, [trip.id, round_trip.id])]

    # travel_values = [(5, 0, 0),
    #                  (0, 0, {
    #                      'travel_date': self.from_date,
    #                      'src_loc_id': self.location_id.id,
    #                      'dest_loc_id': self.location_dest_id.id,
    #                  }),
    #                  (0, 0, {
    #                      'travel_date': self.to_date,
    #                      'src_loc_id': self.location_dest_id.id,
    #                      'dest_loc_id': self.location_id.id,
    #                  })
    #                  ]
    # # travel_records = self.env['multi.city.details'].create(travel_values)
    # self.write({
    #     'travel_details': travel_values
    # })
    @api.constrains('civil_id', 'passport_number', 'total_price')
    def _check_identification(self):
        for rec in self:
            if not rec.civil_id and not rec.passport_number:
                raise UserError('Civil Id or Passport Number has to be updated!..')

    @api.onchange('customer_id')
    def change_customer_id(self):
        if self.customer_id:
            self.passport_number = self.customer_id.passport_number
            self.civil_id = self.customer_id.civil_id

    @api.onchange('passport_number', 'civil_id')
    def change_passport_number(self):
        for rec in self:
            if rec.customer_id:
                if rec.passport_number and rec.customer_id.passport_number != rec.passport_number:
                    self.customer_id.write({
                        'passport_number': self.passport_number
                    })
                elif rec.civil_id and rec.customer_id.civil_id != rec.civil_id:
                    self.customer_id.write({
                        'civil_id': self.civil_id
                    })

    # @api.onchange('passport_number')
    # def change_passport_number(self):
    #     if self.passenger_name:
    #         partner = self.env['res.partner'].search([('name', '=', self.passenger_name)])
    #         partner.write({
    #             'email': self.passport_number
    #         })
    #     if self.customer_id:
    #         self.customer_id.write({
    #             'email': self.passport_number
    #         })

    # @api.onchange('passenger_name')
    # def change_passenger_name(self):
    #     if self.passenger_name:
    #         partner_obj = self.env['res.partner']
    #         new_partner = partner_obj.create({
    #             'name': self.passenger_name,
    #         })
    #         self.corporate_id.write({
    #             'child_ids': [(4, new_partner.id)]
    #         })

    # @api.onchange('odoo_meter_reading_ending', 'odoo_meter_reading_starting')
    # def onchange_meter_reading(self):
    #     """Function to check odoo meter reading changes"""
    #     if self.odoo_meter_reading_ending < self.odoo_meter_reading_starting:
    #         raise UserError("Ending reading should be greater start reading")

    @api.onchange('rent_start_date', 'rent_end_date')
    def onchange_rent_date(self):
        """Function to check odoo meter reading changes"""
        if self.rent_end_date and self.rent_start_date:
            if self.rent_end_date < self.rent_start_date:
                raise UserError("Ending date should be greater start date")

    @api.depends('rent_start_date', 'rent_end_date', 'odoo_meter_reading_starting', 'odoo_meter_reading_ending',
                 'price', 'rent_type', 'additional_cost', 'travel_details')
    def compute_total_price(self):
        """Compute total price for rental"""
        for rec in self:
            total = rec.price
            days = 1
            months = 1
            years = 1
            if rec.rent_start_date and rec.rent_end_date:
                delta = relativedelta.relativedelta(rec.rent_end_date, rec.rent_start_date)
                if rec.rent_type == 'day':
                    days = delta.days
                    total = rec.price * (1 + days)
                if rec.rent_type == 'month':
                    months = delta.months
                    total = rec.price * (1 + months)
                if rec.rent_type == 'year':
                    years = delta.years
                    total = rec.price * (years)
            # if rec.odoo_meter_reading_ending:
            #     total = rec.price * (rec.odoo_meter_reading_ending - rec.odoo_meter_reading_starting)
            if rec.additional_cost:
                total += rec.additional_cost
            for td in rec.travel_details:
                total += td.price
            rec.total_price = total

    @api.constrains('location_id', 'location_dest_id')
    def _check_loc_des_same(self):
        for record in self:
            if record.location_id and record.location_dest_id:
                if record.location_id == record.location_dest_id:
                    raise ValidationError("Location and Destination cannot be the same.")

    # @api.constrains('flight_type', 'passport_details')
    # def _validate_passport_details(self):
    #     for rec in self:
    #         if rec.flight_type == 'inter' and not rec.passport_details:
    #             raise ValidationError("Passport details are mandatory for international flights")
    # @api.depends('travel_details.price')
    # def compute_rate(self):
    #     for rec in self:
    #         if rec.travel_details:
    #             rate = 0
    #             for td in rec.travel_details:
    #                 rate += td.price
    #             rec.price = rate


class MultiCityDetails(models.Model):
    _name = 'multi.city.details'
    _description = 'Multi City Details'

    line_id = fields.Many2one('transport.line', 'Travel')
    mode_of_travel = fields.Selection(related='line_id.mode_of_travel', string='Mode Of Travel')
    travel_date = fields.Date('Travel Date', required=True)
    airline_prfd = fields.Many2one('airline', string='Airline Preferred')
    bus_prfd = fields.Many2one('bus.transporter', string='Bus Preferred')
    src_loc_id = fields.Many2one('travel.location', string='From Location', help='From Location', required=True)
    dest_loc_id = fields.Many2one('travel.location', string='To Location', help='To location', required=True)
    price = fields.Float('Price')

    @api.constrains('src_loc_id', 'dest_loc_id')
    def _check_loc_des_same(self):
        for record in self:
            if record.src_loc_id and record.dest_loc_id:
                if record.src_loc_id == record.dest_loc_id:
                    raise ValidationError("Location and Destination cannot be the same.")
