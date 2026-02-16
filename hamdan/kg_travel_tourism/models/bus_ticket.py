# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class BusTicket(models.Model):
    _name = 'bus.ticket'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name"
    _description = "Bus Ticket"

    enquiry_id = fields.Many2one('sale.enquiry', string='Enquiry', help='Enquiry')
    name = fields.Char(string='Sequence', copy=False, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Confirm'),
        ('cancel', 'Cancel')], string='Stage', default="draft", help='State of the flight ticket')
    active = fields.Boolean('Active', default=True)
    passenger_name = fields.Many2one('res.partner', string='Passenger Name', help='Name of the Passengers')
    corporate_id = fields.Many2one('res.partner', string='Corporate', readonly=True)
    customer_name = fields.Char('Corporate Passenger', help='Name of the Passengers')
    is_corporate = fields.Boolean()
    civil_id = fields.Char("Civil Id")
    passport_number = fields.Char("Passport No.")
    bus_transporter = fields.Char("Bus transporter")
    bus = fields.Many2one('bus.transporter', string="Bus", required=True)
    location_id = fields.Many2one('travel.location', string='From Location', help='From Location', required=True)
    location_dest_id = fields.Many2one('travel.location', string='To Location', help='To location', required=True)
    product_id = fields.Many2one('product.product', string="Product", required=True,
                                 domain="[('detailed_type', '=', 'service'), ('company_id', 'in', [company_id, False])]")
    transport_line_id = fields.Many2one('transport.line', string="Transport line")
    reference_number = fields.Char(string='Ticket Reference')
    cancel_reference_number = fields.Char(string='Cancel Reference')
    price = fields.Monetary('Price', currency_field='currency_id',
                            help='price change based on km travelled')
    date_of_travel = fields.Date('Date of Travel')
    mode_of_travel = fields.Selection(
        [("one_way", "One Way"), ("round_trip", "Round Trip"), ('multi_city', 'Multi city')],
        string="Mode Of Travel",
        default="round_trip",
        tracking=True, help='Mode Of Travel')
    bus_addons_line_ids = fields.One2many('bus.addons.line', 'bus_line_id','Addons')


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "bus.ticket"
                )
        return super().create(vals_list)

    def action_cancel(self):
        """
        Cancels the bus ticket
        :return:
        """

        self.write({'state': 'cancel'})

    def action_confirm(self):
        """
        Confirm the bus ticket
        :return:
        """
        for rec in self:
            rec.write({'state': 'done'})

    def action_refund(self):
        invoice_line = self.env['account.move.line'].search([('bus_ticket_id', '=', self.id)], limit=1)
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
                'name': _('Bus Ticket Refund'),
                'type': 'ir.actions.act_window',
                'res_model': 'account.move.reversal',
                'view_mode': 'form',
                'target': 'new',
                'view_id': self.env.ref('account.view_account_move_reversal').id,
                'res_id': credit_note_wizard.id,
            }
            return action


class BusAddonsLine(models.Model):
    _name = "bus.addons.line"

    bus_line_id = fields.Many2one('bus.ticket', 'Addons')
    product_id = fields.Many2one('product.product', 'Product')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    sale_id = fields.Many2one('sale.order')
    amount = fields.Monetary('Amount')
