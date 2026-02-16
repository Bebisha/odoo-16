# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class SaleEnquiry(models.Model):
    _name = 'sale.enquiry'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "name"
    _order = "name desc"
    _description = "Sale Enquiry"

    active = fields.Boolean('Active', default=True)
    name = fields.Char(string='Sequence', readonly=True, copy=False)
    opportunity = fields.Char(string='Opportunity', copy=False, help='Opportunity')
    expected_revenue = fields.Monetary('Revenue', currency_field='currency_id',
                                       help='Revenue expected from this enquiry')
    probability = fields.Float('Probability', help='Probability for the conversion in to sale order')

    partner_id = fields.Many2one('res.partner', string='Customer', help='Name of the customer',
                                 required=True)
    partner_ids = fields.Many2many('res.partner', string='Customer', help='Customers', compute='get_partner_ids')
    email = fields.Char(string='Email', tracking=True, help='Email address of the customer')
    phone = fields.Char(string='Phone', help='Phone number of the customer')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 help='Name of the company')
    salesperson = fields.Many2one('res.users', string='Salesperson', default=lambda self: self.env.user,
                                  help='Sales person related to this enquiry')
    expected_closing = fields.Date(string='Expected Closing', help='Expected closing date for the enquiry')
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'High'),
    ], string="Priority", help='Priority for the enquiry')  # used to order
    tags = fields.Many2many('res.partner.category', string='Tags', help='Tags related to this enquiry')
    note = fields.Html(string='Internal Note', help="Description related to this enquiry")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Confirm'),
        ('cancel', 'Cancel')], string='Stage', default="draft", help='State of the enquiry')
    enquiry_type = fields.Selection(
        [("individual", "Individual"), ("corporate", "Corporate"), ("family", "Sheikh Family")],
        string="Enquiry Type",
        default="individual",
        readonly=True, tracking=True, help='Type of the enquiry')

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    sale_order_count = fields.Integer('Sale Order', compute='_get_sale_order_count')
    sale_order_create = fields.Boolean('Sale Order', default=False, copy=False)

    flight_ticket_ids = fields.One2many('flight.ticket', 'enquiry_id', help='Details of flight tickets')
    transport_line_ids = fields.One2many('transport.line', 'enquiry_id', copy=True, help='Details of transportation')
    corporate_id = fields.Many2one('res.partner', string="Corporate Name", domain="[('is_company', '=', True)]")
    bus_ticket_count = fields.Integer(string="Bus Ticket Count", help="Number of Bus tickets",
                                      compute='_get_ticket_count')
    flight_ticket_count = fields.Integer(string="Flight Ticket Count", help="Number of Flight tickets",
                                         compute='_get_ticket_count')
    rental_order_count = fields.Integer(string="Rental Order Count", help="Number of Rental Order",
                                        compute='_get_ticket_count')
    total_price = fields.Monetary('Total Price', compute="compute_total_price", store=True,
                                  currency_field='currency_id',
                                  help='Additional cost')
    date = fields.Date(string='Date', help='Enquiry date', default=fields.Date.today())

    addons_line_ids = fields.One2many('addons.line', 'line_id', 'Addons Details', ondelete="cascade")
    sale_id = fields.Many2one('sale.order')
    is_sale_confirm = fields.Boolean(compute='_compute_sale_confirm', default=False)
    flight_ids = fields.One2many('flight.ticket', 'enquiry_id', help='Details of flight tickets')
    bus_ids = fields.One2many('bus.ticket', 'enquiry_id')
    rental_ids = fields.One2many('rental.order', 'enquiry_id')
    ticket_type = fields.Selection([("air", "Air"), ("bus", "Bus"), ("rental", "Rental")], string="Transport Type",
                                   default="air", required=True)
    hr_travel_ticket = fields.Many2one('hr.travel.ticket')

    branch_id = fields.Many2one("res.branch", string='Branch', store=True,
                                readonly=False,
                                compute="_compute_branch")

    @api.depends('company_id')
    def _compute_branch(self):
        for order in self:
            order.branch_id = False
            if len(self.env.user.branch_ids) == 1:
                company = self.env.company
                so_company = order.company_id if order.company_id else self.env.company
                branch_ids = self.env.user.branch_ids
                branch = branch_ids.filtered(
                    lambda branch: branch.company_id == so_company)
                if branch:
                    order.branch_id = branch.ids[0]
                else:
                    order.branch_id = False

    allowed_branch_ids = fields.Many2many('res.branch', store=True,
                                          string="Allowed Branches",
                                          compute='_compute_allowed_branch_ids')

    @api.depends('company_id')
    def _compute_allowed_branch_ids(self):
        for so in self:
            so.allowed_branch_ids = self.env.user.branch_ids.ids

    @api.onchange('ticket_type')
    def onchange_ticket_type(self):
        for rec in self:
            if rec.transport_line_ids:
                raise UserError(
                    _('Ticket type cannot be changed after adding transport information. To change the transport type please delete the existing transport informations'))

    @api.depends('enquiry_type')
    def get_partner_ids(self):
        partner_obj = self.env['res.partner'].sudo()
        domain = ['|', ('company_id', '=', False), ('company_id', '=', self.env.company.id), ]
        if self.enquiry_type == 'individual':
            domain += [('is_company', '=', False)]
        elif self.enquiry_type == 'corporate':
            domain += [('is_company', '=', True)]
        else:
            domain += [('is_sheikh', '=', True)]
        partner_ids = partner_obj.search(domain)
        self.partner_ids = partner_ids.ids

    @api.onchange('enquiry_type')
    def onchange_enquiry_type(self):
        if self.partner_id:
            self.partner_id = False

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        """
        :return:
        """
        if self.partner_id:
            self.email = self.partner_id.email

    @api.depends('transport_line_ids')
    def compute_total_price(self):
        """
        Compute the total price from orderlines
        :return:
        """
        for rec in self:
            rec.total_price = sum(self.transport_line_ids.mapped('total_price'))

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('sale.enquiry') or '/'
        rec = super(SaleEnquiry, self).create(vals)
        return rec

    def action_confirm(self):
        """Function to confirm enquiry"""
        if not self.transport_line_ids:
            raise ValidationError("Please provide transport information's")
        no_price = self.transport_line_ids.filtered(lambda x: x.total_price <= 0)
        if no_price:
            raise ValidationError("Total Price should be a positive value")
        flight_ticket_obj = self.env['flight.ticket'].sudo()
        bus_ticket_obj = self.env['bus.ticket'].sudo()
        rental_obj = self.env['rental.order'].sudo()
        for line in self.transport_line_ids:
            passenger = line.customer_id.id
            if self.enquiry_type == 'corporate':
                passenger = line.passenger_name.id

            if line.ticket_type == 'air':
                air_vals = {
                    'passport_number': line.passport_number,
                    'civil_id': line.civil_id,
                    'passenger_name': passenger,
                    'passport_details': line.passport_details,
                    'ticket_class': line.ticket_class,
                    'dob': line.dob,
                    'extra_baggage': line.extra_baggage,
                    'meal_plan': line.meal_plan,
                    'seat_preference': line.seat_preference,
                    # 'airline_preferred': line.airline_prfd.id,
                    'wheel_chair': line.wheel_chair,
                    'refundable': line.refundable,
                    'flight_type': line.flight_type,
                    'mode_of_travel': line.mode_of_travel,
                    'enquiry_id': line.enquiry_id.id,
                    'product_id': int(self.env['ir.config_parameter'].sudo().get_param('air_ticket_product_id')),
                    'transport_line_id': line.id
                }
                if line.mode_of_travel == 'one_way':
                    air_vals.update({
                        'airline_preferred': line.airline_prfd.id,

                        'location_id': line.location_id.id,
                        'location_dest_id': line.location_dest_id.id,
                        'date_of_travel': line.date_of_travel,
                        'price': line.price
                    })
                    flight_ticket_obj.create(air_vals)
                else:
                    for rec in line.travel_details:
                        air_vals.update({
                            'airline_preferred': rec.airline_prfd.id,
                            'location_id': rec.src_loc_id.id,
                            'location_dest_id': rec.dest_loc_id.id,
                            'date_of_travel': rec.travel_date,
                            'price': rec.price
                        })
                        flight_ticket_obj.create(air_vals)
                if flight_ticket_obj:
                    self.write({'flight_ids': [(4, flight_ticket_obj.id)]})

            elif line.ticket_type == 'bus':
                bus_vals = {
                    'civil_id': line.civil_id,
                    'passport_number': line.passport_number,
                    'passenger_name': passenger,
                    # 'location_id': line.location_id.id,
                    # 'location_dest_id': line.location_dest_id.id,
                    'enquiry_id': line.enquiry_id.id,
                    'product_id': int(self.env['ir.config_parameter'].sudo().get_param('bus_ticket_product_id')),
                    'transport_line_id': line.id
                }
                if line.mode_of_travel == 'one_way':
                    bus_vals.update({
                        'bus': line.bus.id,
                        'location_id': line.location_id.id,
                        'location_dest_id': line.location_dest_id.id,
                        'date_of_travel': line.date_of_travel,
                        'price': line.price
                    })
                    bus_ticket_obj.create(bus_vals)
                else:
                    for rec in line.travel_details:
                        bus_vals.update({
                            'bus': rec.bus_prfd.id,
                            'location_id': rec.src_loc_id.id,
                            'location_dest_id': rec.dest_loc_id.id,
                            'date_of_travel': rec.travel_date,
                            'price': rec.price
                        })
                        bus_ticket_obj.create(bus_vals)
                if bus_ticket_obj:
                    self.write({'bus_ids': [(4, bus_ticket_obj.id)]})

            else:
                rental_vals = {
                    'vehicle_type': line.vehicle_type,
                    'civil_id': line.civil_id,
                    'passport_number': line.passport_number,
                    'partner_id': passenger,
                    'rent_type': line.rent_type,
                    'vehicle_id': line.vehicle_id.id,
                    'ext_vehicle_id': line.ext_vehicle_id.id,
                    'odoo_meter_reading_starting': line.odoo_meter_reading_starting,
                    'odoo_meter_reading_ending': line.odoo_meter_reading_ending,
                    'enquiry_id': line.enquiry_id.id,
                    'product_id': int(self.env['ir.config_parameter'].sudo().get_param('rental_ticket_product_id')),
                    'price': line.price,
                    'rent_start_date': line.rent_start_date,
                    'rent_end_date': line.rent_end_date,
                    'additional_cost': line.additional_cost,
                    'transport_line_id': line.id
                }
                rental_order = rental_obj.create(rental_vals)
                rental_order.compute_total_price()
                if rental_order:
                    self.write({'rental_ids': [(4, rental_order.id)]})

        self.write({'state': 'done'})

    def action_cancel(self):
        """Function to cancel enquiry and create credit note for the invoice"""
        sale_order = self.env['sale.order'].search([('enquiry_id', '=', self.id)])
        self.write({'state': 'cancel'})
        if sale_order:
            invoices = sale_order.order_line.invoice_lines.move_id.filtered(
                lambda r: r.move_type in ('out_invoice'))
            if invoices:
                credit_note_wizard = self.env['account.move.reversal'].with_context(active_ids=invoices.ids,
                                                                                    active_model='account.move').create(
                    {
                        'refund_method': 'refund',
                        'reason': 'Sale return Refund',
                        'date_mode': 'entry',
                        'journal_id': invoices.journal_id.id,
                    })
                action = {
                    'name': _('Reverse Moves'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'account.move.reversal',
                    'view_mode': 'form',
                    # 'view_id':self.env.ref("account.action_view_account_move_reversal", False).id,
                    'target': 'new',
                    'res_id': credit_note_wizard.id,
                }

                return action
        self.env['flight.ticket'].search([('enquiry_id', '=', self.id)]).action_cancel()
        self.env['bus.ticket'].search([('enquiry_id', '=', self.id)]).action_cancel()
        self.env['rental.order'].search([('enquiry_id', '=', self.id)]).action_cancel()

    def action_reset_draft(self):
        """Function to reset draft"""
        self.write({'state': 'draft', 'sale_order_create': False})

    def create_quotation(self):
        """Function to create quotation"""
        vals = self._prepare_quotation_lines()
        sale = self.env['sale.order'].sudo().create({
            'user_id': self.salesperson.id,
            'partner_id': self.partner_id.id,
            'enquiry_id': self.id,
            'company_id': self.env.company.id,
            'branch_id': self.branch_id.id,
            'order_line': vals

        })
        self.sale_order_create = True
        self.sale_id = sale.id

    @api.depends('sale_id')
    def _compute_sale_confirm(self):
        if self.sale_id and self.sale_id.state in ['done', 'sale']:
            self.is_sale_confirm = True
        else:
            self.is_sale_confirm = False

    def _prepare_quotation_lines(self):
        """Preparing Quotation Lines"""
        order_lines = []
        for line in self.transport_line_ids:
            if line.ticket_type == 'air':
                air_ticket_id = int(self.env['ir.config_parameter'].sudo().get_param('air_ticket_product_id'))
                air_ticket_obj = self.env['product.product'].browse(air_ticket_id)
                flight_ticket_ids = self.env['flight.ticket'].search(
                    [('state', '=', 'draft'), ('transport_line_id', '=', line.id)])
                for rec in flight_ticket_ids:
                    desc_name = rec.passenger_name.name
                    order_lines.append((0, 0, {
                        'product_id': air_ticket_obj.id,
                        'product_uom_qty': 1,
                        'price_unit': rec.price,
                        'name': '{}- Ticket to {}'.format(desc_name, rec.location_dest_id.name),
                        'company_id': self.env.company.id,
                        'flight_ticket_id': rec.id,
                        'airline_prfd': rec.airline_preferred.id,
                        # 'mode_of_travel': rec.mode_of_travel,
                        'transport_line_id': line.id
                    }))

            elif line.ticket_type == 'bus':
                bus_ticket_id = int(self.env['ir.config_parameter'].sudo().get_param('bus_ticket_product_id'))
                bus_ticket_obj = self.env['product.product'].browse(bus_ticket_id)
                bus_ticket_ids = self.env['bus.ticket'].search(
                    [('state', '=', 'draft'), ('transport_line_id', '=', line.id)])
                desc_name = line.customer_id.name
                for rec in bus_ticket_ids:
                    bus_ticket_vals = {
                        'product_uom_qty': 1,
                        'price_unit': rec.price,
                        'company_id': self.env.company.id,
                        'product_id': bus_ticket_obj.id,
                        'name': '{}- Ticket to {}'.format(desc_name, rec.location_dest_id.name),
                        'bus_ticket_id': rec.id,
                        'bus_prfd': rec.bus.id,
                        'transport_line_id': line.id

                    }
                    order_lines.append((0, 0, bus_ticket_vals))
            else:
                rental_id = int(self.env['ir.config_parameter'].sudo().get_param('rental_ticket_product_id'))
                rental_obj = self.env['product.product'].browse(rental_id)
                desc_name = line.customer_id.name
                rental_order_id = self.env['rental.order'].search(
                    [('state', '=', 'draft'), ('transport_line_id', '=', line.id)])
                rental_vals = {
                    'product_uom_qty': 1,
                    'price_unit': line.total_price,
                    'company_id': self.env.company.id,
                    'product_id': rental_obj.id,
                    'name': 'Rental Order for {} from {} to {}'.format(desc_name, line.rent_start_date,
                                                                       line.rent_end_date),
                    'rental_id': rental_order_id.id,
                    'rental_vehicle_no': line.vehicle_id.license_plate or line.ext_vehicle_id.license_plate,
                    'rental_vehicle_type': line.vehicle_type,
                }
                order_lines.append((0, 0, rental_vals))
        return order_lines

    def _get_sale_order_count(self):
        """Function to get sale order count"""
        for res in self:
            sale_order_count = self.env['sale.order'].search_count([('enquiry_id', '=', res.id)])
            res.sale_order_count = sale_order_count

    def _get_ticket_count(self):
        """Function to get bus,flight and rental count"""
        flight_ticket_obj = self.env['flight.ticket']
        bus_ticket_obj = self.env['bus.ticket']
        rental_obj = self.env['rental.order']
        for res in self:
            res.flight_ticket_count = flight_ticket_obj.search_count([('enquiry_id', '=', res.id)])
            res.bus_ticket_count = bus_ticket_obj.search_count([('enquiry_id', '=', res.id)])
            res.rental_order_count = rental_obj.search_count([('enquiry_id', '=', res.id)])

    def viw_sale_orders(self):
        """Function to view sale orders"""
        return {
            'name': 'Sale Order',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'sale.order',
            'domain': [('enquiry_id', '=', self.id)],
        }

    def viw_flight_tickets(self):
        """Function to view flight tickets"""
        return {
            'name': 'Flight Tickets',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'flight.ticket',
            'domain': [('enquiry_id', '=', self.id)],
        }

    def viw_bus_tickets(self):
        """Function to view bus ticket"""
        return {
            'name': 'Bus Tickets',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'bus.ticket',
            'domain': [('enquiry_id', '=', self.id)],
        }

    def viw_rental_orders(self):
        """Function to view sale orders"""
        return {
            'name': 'Rental Orders',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'rental.order',
            'domain': [('enquiry_id', '=', self.id)],
        }

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id:
            self.email = self.partner_id.email
            self.phone = self.partner_id.phone

    def create_addons_order(self):
        orderline = []
        for rec in self.addons_line_ids:
            if not rec.sale_id:
                orderline.append((0, 0, {
                    'product_id': rec.product_id.id,
                    'product_uom_qty': 1,
                    'price_unit': rec.amount,
                    'name': rec.product_id.name,
                    'company_id': self.env.company.id,
                    'flight_ticket_id': rec.ticket_id.id,
                    'bus_ticket_id': rec.bus_ticket_id.id

                }))

        if orderline:
            sale_order = self.env['sale.order'].sudo().create({
                'user_id': self.salesperson.id,
                'partner_id': self.partner_id.id,
                'enquiry_id': self.id,
                'company_id': self.env.company.id,
                'order_line': orderline
            })
            for line in self.addons_line_ids:
                if not line.sale_id:
                    line.sale_id = sale_order.id
                    if line.ticket_id:
                        line.ticket_id.write({
                            'flight_addons_line_ids': [(0, 0, {
                                'product_id': line.product_id.id,
                                'amount': line.amount,
                                'sale_id': line.sale_id.id
                            })]})
                    elif line.bus_ticket_id:
                        line.bus_ticket_id.write({
                            'bus_addons_line_ids': [(0, 0, {
                                'product_id': line.product_id.id,
                                'amount': line.amount,
                                'sale_id': line.sale_id.id
                            })]})
        else:
            raise ValidationError("No extra addons added")


class AddonsLine(models.Model):
    _name = "addons.line"

    line_id = fields.Many2one('sale.enquiry', 'Addons')
    ticket_id = fields.Many2one("flight.ticket")
    bus_ticket_id = fields.Many2one("bus.ticket")
    rental_order_id = fields.Many2one('rental.order')
    product_id = fields.Many2one('product.product', 'Product', required=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    amount = fields.Monetary('Amount')
    sale_id = fields.Many2one('sale.order')
    flight_ids = fields.One2many('flight.ticket', 'enquiry_id', related='line_id.flight_ids')
    bus_ids = fields.One2many('bus.ticket', 'enquiry_id', related='line_id.bus_ids')
    rental_ids = fields.One2many('rental.order', 'enquiry_id', related='line_id.rental_ids')

    @api.onchange('flight_ids', 'bus_ids', 'rental_ids')
    def onchange_ticket(self):
        return {'domain': {'ticket_id': [('enquiry_id', '=', self.line_id._origin.id)],
                           'bus_ticket_id': [('enquiry_id', '=', self.line_id._origin.id)],
                           'rental_order_id': [('enquiry_id', '=', self.line_id._origin.id)]}}
