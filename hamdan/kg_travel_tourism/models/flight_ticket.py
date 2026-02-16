# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class FlightTicket(models.Model):
    _name = 'flight.ticket'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name"
    _description = "Flight Ticket"

    name = fields.Char(string='Sequence', copy=False, readonly=True)

    passenger_name = fields.Many2one('res.partner', string='Passenger Name',
                                     help='Name of the Passengers')
    corporate_id = fields.Many2one('res.partner', string='Corporate', readonly=True)
    customer_name = fields.Char('Corporate Passenger', help='Name of the Passengers')
    is_corporate = fields.Boolean()
    passport_number = fields.Char(string="Passport Number", help='Passport number')
    passport_details = fields.Many2many('ir.attachment', string='Passport Details (Image/PDF)',
                                        help='Details of the Passport')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    ticket_class = fields.Selection(
        [("first_class", "First Class"), ("business_class", "Business Class"), ("economy_class", "Economy Class")],
        string="Ticket Class",
        default="first_class",
        tracking=True, help='Type of the ticket class')
    dob = fields.Date("Date Of Brith")
    extra_baggage = fields.Float("Extra Baggege(KG)")
    meal_plan = fields.Char(string="Meal Plan")
    seat_preference = fields.Char("Seat Preference")
    airline_preferred = fields.Many2one('airline', string='Airline Preferred')
    wheel_chair = fields.Boolean("Wheel Chair", default=False)
    refundable = fields.Boolean("Refundable", default=False)
    flight_type = fields.Selection([('domestic', 'Domestic'), ('inter', 'International')], string="Type Of Flight",
                                   default="domestic")

    mode_of_travel = fields.Selection(
        [("one_way", "One Way"), ("round_trip", "Round Trip"), ('multi_city', 'Multi city')],
        string="Mode Of Travel",
        default="round_trip",
        tracking=True, help='Mode Of Travel')
    location_id = fields.Many2one('travel.location', string='From Location', help='From Location', required=True)
    location_dest_id = fields.Many2one('travel.location', string='To Location', help='To location', required=True)
    enquiry_id = fields.Many2one('sale.enquiry', string='Enquiry', help='Enquiry')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Confirm'),
        ('cancel', 'Cancel')], string='Stage', default="draft", help='State of the flight ticket')
    sale_order_create = fields.Boolean('Sale Order', default=False)
    active = fields.Boolean('Active', default=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)

    product_id = fields.Many2one('product.product', string="Product", required=True,
                                 domain="[('detailed_type', '=', 'service'), ('company_id', 'in', [company_id, False])]")
    sale_order_line_id = fields.Many2one('sale.order.line', string="order line")
    transport_line_id = fields.Many2one('transport.line', string="Transport line")
    reference_number = fields.Char(string='Ticket Reference')
    cancel_reference_number = fields.Char(string='Cancel Reference')
    price = fields.Monetary('Price', currency_field='currency_id',
                            help='price change based on km travelled')
    date_of_travel = fields.Date('Date of Travel')
    is_refund = fields.Boolean(default=False)
    civil_id = fields.Char("Civil Id")
    flight_addons_line_ids = fields.One2many('flight.addons.line', 'flight_line_id','Addons')
    vendor_id = fields.Many2one('res.partner', string="Vendor", help="Vendor")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "flight.ticket"
                )
        return super().create(vals_list)

    # @api.onchange('passenger_name')
    # def change_passenger_name(self):
    #     if self.passenger_name:
    #         self.passport_number = self.passenger_name.passport_number

    def action_cancel(self):
        """
        Cancels the flight ticket
        :return:
        """

        self.write({'state': 'cancel'})

    def action_confirm(self):
        """
        Confirm the flight ticket
        :return:
        """
        for rec in self:
            rec.write({'state': 'done',
                       # 'vendor_id' : '',
                       # 'airline_preferred' :'',
            })

    # def _delete_all(self):
    #     self.env['flight.ticket'].search([]).unlink()

    def action_refund(self):
        invoice_line = self.env['account.move.line'].search([('flight_ticket_id', '=', self.id)], limit=1)
        if invoice_line:
            invoice = invoice_line.move_id
            credit_note_wizard = self.env['account.move.reversal'].with_context(
                {'active_ids': [invoice.id], 'active_id': invoice.id, 'active_model': 'account.move'}).create(
                {
                    'date_mode': 'custom',
                    'journal_id': invoice.journal_id.id,
                    'date': fields.Date.today()
                }
            )
            action = {
                'name': _('Flight Ticket Refund'),
                'type': 'ir.actions.act_window',
                'res_model': 'account.move.reversal',
                'view_mode': 'form',
                'target': 'new',
                'view_id': self.env.ref('account.view_account_move_reversal').id,
                'res_id': credit_note_wizard.id,
            }
            self.is_refund = True
            return action


class FlightAddonsLine(models.Model):
    _name = "flight.addons.line"

    flight_line_id = fields.Many2one('flight.ticket', 'Addons')
    product_id = fields.Many2one('product.product', 'Product')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    sale_id = fields.Many2one('sale.order')
    amount = fields.Monetary('Amount')