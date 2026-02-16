# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

from dateutil import relativedelta

class RentalOrder(models.Model):
    _name = 'rental.order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name"
    _description = "Rental Order"

    enquiry_id = fields.Many2one('sale.enquiry', string='Enquiry', help='Enquiry')
    name = fields.Char(string='Sequence', copy=False, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    partner_id = fields.Many2one('res.partner', string="Customer")
    corporate_id = fields.Many2one('res.partner', string='Corporate', readonly=True)
    customer_name = fields.Char('Corporate Passenger', help='Name of the Customer')
    is_corporate = fields.Boolean()
    vehicle_type = fields.Selection(
        [("own", "Own Vehicle"), ("external", "External Vehicle")],
        string="Vehicle Type",
        default="own",
        tracking=True, help='Type Of vehicle')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Confirm'),('in_progress','In-progress'),('return','Returned'),
        ('cancel', 'Cancel')], string='Stage', default="draft", help='State of the flight ticket')
    active = fields.Boolean('Active', default=True)
    rent_type = fields.Selection(
        [("day", "Day"), ("month", "Month"), ("year", "Year")],
        string="Mode Of Travel",
        default="day",
        tracking=True, help='Mode Of Travel')
    vehicle_id = fields.Many2one('fleet.vehicle', 'Vehicle', domain=[('rent_ok', '=', True), ('is_available', '=', True)])
    ext_vehicle_id = fields.Many2one('external.vehicle', 'Vehicle', domain=[('rent_ok', '=', True),('is_available', '=', True)])
    odoo_meter_reading_starting = fields.Float("Odoo Meter Reading Starting")
    odoo_meter_reading_ending = fields.Float("Odoo Meter Reading Ending")
    price = fields.Monetary('Price', currency_field='currency_id',
                            help='price change based on km travelled')
    rent_start_date = fields.Date("Start Date")
    rent_end_date = fields.Date("End Date")
    additional_cost = fields.Monetary('Additional Cost', currency_field='currency_id',
                                      help='Additional cost')
    total_price = fields.Monetary('Total Price', compute="compute_total_price", store=True,
                                  currency_field='currency_id',
                                  help='Additional cost')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    civil_id = fields.Char("Civil Id")
    passport_number = fields.Char("Passport No.")
    transport_line_id = fields.Many2one('transport.line', string="Transport line")


    @api.onchange('odoo_meter_reading_ending', 'odoo_meter_reading_starting')
    def onchange_meter_reading(self):
        """Function to check odoo meter reading changes"""
        if self.odoo_meter_reading_ending < self.odoo_meter_reading_starting:
            raise UserError("Ending reading should be greater start reading")

    @api.onchange('rent_start_date', 'rent_end_date')
    def onchange_rent_date(self):
        """Function to check odoo meter reading changes"""
        if self.rent_end_date and self.rent_start_date:
            if self.rent_end_date < self.rent_start_date:
                raise UserError("Ending date should be greater start date")

    @api.depends('rent_start_date', 'rent_end_date',
                 'price', 'rent_type', 'additional_cost')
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
                    total = rec.price * (1 + years)

            if rec.additional_cost:
                total += rec.additional_cost
            rec.total_price = total


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "rental.order"
                )
        return super().create(vals_list)

    def action_confirm(self):
        """
        Confirm the rental order
        :return:
        """
        self.write({'state': 'done'})

    def action_cancel(self):
        """
        Cancels the rental order
        :return:
        """
        self.write({'state': 'cancel'})

    def pickup_vehicle(self):
        """
        Function to pick up the vehicle
        :return:
        """
        if self.vehicle_type == 'own':
            self.vehicle_id.is_available = False
        else:
            self.ext_vehicle_id.is_available = False
        self.write({'state': 'in_progress'})


    def return_vehicle(self):
        """
        Function to return the vehicle
        :return:
        """
        if self.vehicle_type == 'own':
            self.vehicle_id.is_available = True
        else:
            self.ext_vehicle_id.is_available = True
        self.write({'state': 'return'})
