# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class JourneyPlan(models.Model):
    _name = 'journey.plan'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']
    _description = 'Journey Plan'
    _order = "journey_seq desc"
    _rec_name = 'journey_seq'

    def _default_hazard_type(self):
        hazard_type = self.env['hazard.type'].search([('is_required', '=', True)])
        return [(0, 0, {'hazard_id': record.id}) for record in hazard_type]

    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer", required=True,
                                 copy=True)
    email = fields.Char(string="Email", help="Email of the Customer", related='partner_id.email', readonly=False,
                        copy=True)
    phone = fields.Char(string="Phone", help="Phone of the Customer", related='partner_id.phone', readonly=False,
                        copy=True)
    street = fields.Char(string="Address", help="Address of the Customer", related='partner_id.street', readonly=False,
                         copy=True)
    driver_id = fields.Many2one('res.partner', string='Driver', help="Name of the Driver",
                                domain=[('is_driver', '=', True)])
    driver_mobile = fields.Char(string="Driver Ph No:")
    date = fields.Date(string="Document Date", help="Date of the journey", default=fields.date.today(), copy=True)
    time_departure = fields.Datetime(string="Departure", default=fields.date.today())
    time_arrival = fields.Datetime(string="Arrival")
    location_id = fields.Many2one('journey.location', string='Place of Departure', help='From Location', copy=True)
    location_dest_id = fields.Many2one('journey.location', string="Place of Arrival", help='To Location', copy=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Info', help='Info of the Vehicle', copy=True)
    vehicle_no = fields.Char(string="Vehicle No", help='Name of the vehicle', related='vehicle_id.license_plate')
    purpose = fields.Char(string='Purpose', help='Purpose of the Journey', copy=True)
    create_hti = fields.Boolean(string='HTI', default=False)
    route_plan = fields.Many2one('route.plan', string='Route Plan', copy=True)
    approved_by = fields.Many2one('res.users', string='Approved By', help='Approver of the Journey Plan')
    hti = fields.Many2one('hti.journey', string='HTI')
    type = fields.Char(string='Type of Load', copy=True)
    load_type_id = fields.Many2one('load.type', string='Type of Load', copy=True)
    driver_destination = fields.Boolean(string="Will the Driver reach his destination before Dark ?", )
    counseling = fields.Boolean(string="Counselling for Driver")
    ivms = fields.Boolean(string="IVMS functions Properly ?")
    fuel = fields.Boolean(string="Fuel Sufficient Fuel Card Available ?")
    daily_check = fields.Boolean(string="Vehicle Daily Check ")
    odometer = fields.Boolean(string="Odometers Functions Properly ?")
    journey_seq = fields.Char(string='Sequence', copy=False, readonly=False, index=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company, required=True)
    journey_ids = fields.One2many('journey.plan', 'journeys_id', copy=True)
    journeys_id = fields.Many2one('journey.plan')
    sale_order_id = fields.Many2one('transport.quotation', string='Transport Quotation')
    company_partner_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    is_transport = fields.Boolean('Transport', related="company_partner_id.transport")
    state = fields.Selection(selection=[
        ('draft', "Draft"),
        ('open', 'Open'),
        ('done', 'Completed'),
        ('cancel', "Cancelled"),
    ], string="State", help='Status of the Journey Plan', readonly=True, copy=False, index=True, tracking=3,
        default='draft')
    hazards_ids = fields.One2many('hazards.detail', 'journey_id', string="Hazards", default=_default_hazard_type,
                                  copy=True)
    resting_stop_ids = fields.One2many('resting.detail', 'journey_id', string="Stop/Resting locations", copy=True,
                                       ondelete="set null")
    passenger_ids = fields.One2many('passenger.detail', 'journey_id', string="Passenger", copy=False)
    journey_completion_ids = fields.One2many('journey.completion', 'journey_id', string="Journey Completion",
                                             copy=False)
    night_drive = fields.Selection(selection=[('yes', "Yes"), ('no', 'No')], string="Night Drive",
                                   help='Journey is Night drive or Not ?', copy=True)
    vehicle_ids = fields.One2many('vehicle.details', 'journey_id', string="Vehicle", copy=False)
    selected_vehicle_ids = fields.Many2many('fleet.vehicle', compute='compute_vehicle')
    contract_number = fields.Char('Contract Number', related='sale_order_id.contract_number')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    night_drive_reason = fields.Char(string="Purpose of night drive")
    check_list = fields.Boolean(string="All check list are done", copy=False, default=False)
    # tools = fields.Boolean(string="Tools", copy=False, default=False)

    def request(self):
        for rec in self:
            if not rec.check_list:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _("Check Lists"),
                        'type': 'danger',
                        'message': _("Ensure all check list are done"),
                        'sticky': False,
                    }
                }
            res = super(JourneyPlan, self).request()
            rec.is_req_for_approval = False
            rec.approval_state = 'request'
            return res

    def approve(self):
        res = super(JourneyPlan, self).approve()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if not approval_vals.get('next_approval'):
            self.action_done()
            self.approval_state = 'approve'
        return res

    # @api.onchange('route_plan')
    # def onchange_route_plan(self):
    #     self.resting_stop_ids = False
    #     if self.route_plan:
    #         values = [(5, 0, 0)]
    #         arrival_time = self.time_departure
    #         for line in self.route_plan.resting_stop_ids:
    #             line_arrival_time = arrival_time + timedelta(hours=line.hours_spent)
    #             values.append((0, 0, {
    #                 'stop_journey_location_id': line.stop_journey_location_id,
    #                 'arrival_time': line_arrival_time
    #             }))
    #             arrival_time = line_arrival_time
    #         self.resting_stop_ids = values

    @api.onchange('route_plan')
    def onchange_route_plan(self):
        self.resting_stop_ids = False
        if self.route_plan:
            values = [(5, 0, 0)]
            arrival_time = self.time_departure
            for index, line in enumerate(self.route_plan.resting_stop_ids):
                line_arrival_time = arrival_time + timedelta(hours=line.hours_spent)

                departure_time = False
                if index + 1 < len(self.route_plan.resting_stop_ids):
                    next_line = self.route_plan.resting_stop_ids[index + 1]
                    departure_time = line_arrival_time + timedelta(hours=next_line.hours_spent)

                values.append((0, 0, {
                    'stop_journey_location_id': line.stop_journey_location_id,
                    'arrival_time': line_arrival_time,
                    'departure_time': departure_time,
                }))
                arrival_time = line_arrival_time

            self.resting_stop_ids = values

    @api.constrains('resting_stop_ids', 'resting_stop_ids.arrival_time', 'time_departure', 'time_arrival')
    def check_arrival_time(self):
        if self.time_departure and self.time_arrival and self.resting_stop_ids:
            if any(not self.time_departure < line.arrival_time < self.time_arrival for line in self.resting_stop_ids):
                raise ValidationError(_('Restricting arrival time should be in between journey time !'))
        elif self.time_departure and self.resting_stop_ids and not self.time_arrival:
            if any(self.time_departure > line.arrival_time for line in self.resting_stop_ids):
                raise ValidationError(_('Restricting arrival time should be after journey departure time !'))
        elif self.time_arrival and self.resting_stop_ids and not self.time_departure:
            if any(self.time_arrival < line.arrival_time for line in self.resting_stop_ids):
                raise ValidationError(_('Restricting arrival time should be before journey arrival time !'))

    @api.depends('vehicle_ids')
    def compute_vehicle(self):
        """storing to many2many field"""
        if self.vehicle_ids:
            self.write({
                'selected_vehicle_ids': [(6, 0, self.vehicle_ids.vehicle_id.ids)]
            })
        else:
            self.selected_vehicle_ids = False

    @api.onchange('vehicle_ids')
    def onchange_vehicle_ids(self):
        """Adding the Journey Completion Details based on the Vehicle Details given."""
        if self.vehicle_ids:
            journey_completion_ids = []
            for vehicle in self.vehicle_ids:
                journey_completion_data = {
                    'vehicle_id': vehicle.vehicle_id.id,
                    'driver_id': vehicle.driver_id.id
                }
                journey_completion = self.env['journey.completion'].create(journey_completion_data)
                journey_completion_ids.append(journey_completion.id)
            self.journey_completion_ids = [(6, 0, journey_completion_ids)]

    @api.model_create_multi
    def create(self, vals_list):
        """Function for create sequence"""
        for vals in vals_list:
            if vals.get('journey_seq', 'New') == 'New':
                vals['journey_seq'] = self.env['ir.sequence'].next_by_code(
                    'journey.sequence') or 'New'
        return super(JourneyPlan, self).create(vals_list)

    def action_done(self):
        """ Button action for Confirm Button"""
        if not self.vehicle_ids:
            raise ValidationError(_('Add vehicle information before confirming'))

        self.state = 'open'
        # values = []
        for line in self.vehicle_ids:
            state = self.env['fleet.vehicle.state'].search([('is_inuse', '=', True)])
            line.vehicle_id.state_id = state.id
        #     values.append((0, 0, {
        #         'vehicle_id': line.vehicle_id.id,
        #         'driver_id': line.driver_id.id,
        #     }))
        # self.write({'journey_completion_ids': values})

    def action_complete(self):
        """ Button action for Mark as Done Button"""
        for rec in self.vehicle_ids:
            state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
            rec.vehicle_id.state_id = state.id

        for line in self.journey_completion_ids:
            if (line.total_time and line.km_in and line.km_out) == 0:
                raise ValidationError(
                    "Values of Total time, Km in, Km out in Journey Completion Details must be greater than 0")

        if self.journey_ids and any(j.state == 'draft' for j in self.journey_ids):
            raise ValidationError(
                "You can't complete without completing the route!")
        if self.journey_completion_ids.vehicle_id:
            self.state = 'done'
            sale_order = self.env['transport.quotation'].search([('id', '=', self.sale_order_id.id)])
            if sale_order.state == 'service_order':
                sequence_code = 'sale.sequence'
                if sequence_code:
                    sequence = self.env['ir.sequence'].sudo().next_by_code(sequence_code)
                    sale_order.sale_seq = sequence

        else:
            raise ValidationError(
                "Mandatory Field: Journey Completion Details is not completed.So Journey plan can't be closed")

    def action_cancel_journey(self):
        """ Button action for Cancel Button"""
        self.state = 'cancel'
        enq = self.env['enquiry.transport'].search([('sale_id.journey', '=', self.id)])
        enq.sale_id.state = 'cancel'
        enq.state = 'cancel'
        for rec in self.vehicle_ids:
            state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
            rec.vehicle_id.state_id = state.id

    def action_reset(self):
        """ Button Action for Reset to Draft Button"""
        self.state = 'draft'
        self.journey_completion_ids.unlink()
        self.is_req_for_approval = True
        self.is_done = True
        req = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = req.approval_id._get_initial_approval_structure()
        req._update_approval_state('draft', approval_vals)

    def action_hti(self):
        """ Button action for HTI"""
        for rec in self:
            indent_line_ids = []
            for res in rec.sale_order_id.line_ids:
                indent_line_data = {
                    'product_id': res.product_id.id,
                    'name': res.name,
                    'qty': res.qty,
                    'price_unit': res.price_unit,
                    'discount': res.discount,
                    'tax_ids': [(6, 0, res.tax_ids.ids)],
                    'sub_total': res.sub_total
                }
                indent_line = self.env['indent.line'].create(indent_line_data)
                indent_line_ids.append(indent_line.id)
            hti = self.env['hti.journey'].create({
                'partner_id': rec.partner_id.id,
                'enquiry_id': rec.sale_order_id.enquiry_id.id,
                'transport_quotation_id': rec.sale_order_id.id,
                'departure_place': rec.location_dest_id.id,
                'indent_line_ids': [(6, 0, indent_line_ids)]
            })
            rec.create_hti = True
            rec.hti = hti.id
            return {
                'type': 'ir.actions.act_window',
                'name': 'HTI',
                'view_mode': 'form',
                'res_model': 'hti.journey',
                'res_id': hti.id,

            }

    def action_reroute(self):
        """action reroute """
        journey = self.create({
            'partner_id': self.partner_id.id,
            'journeys_id': self.id
        })
        self.write({
            'journey_ids': [(4, journey.id, 0)]
        })
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journey Plan',
            'view_mode': 'form',
            'res_model': 'journey.plan',
            'res_id': journey.id,
        }

    def show_hti(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'HTI',
            'view_mode': 'form',
            'res_model': 'hti.journey',
            'res_id': self.hti.id,

        }


class HazardsDetail(models.Model):
    _name = 'hazards.detail'
    _description = 'Hazards'

    hazard_id = fields.Many2one('hazard.type', string='Hazard', required=True)
    remark = fields.Char(string='Remark')
    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    journey_id = fields.Many2one('journey.plan', string='Journey')


class VehicleDetail(models.Model):
    _name = 'vehicle.details'
    _description = 'Vehicle'
    _rec_name = 'vehicle_id'

    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Info', help='Info of the Vehicle', required=True)
    vehicle_no = fields.Char(string="Vehicle No", help='Name of the vehicle', related='vehicle_id.license_plate')
    driver_id = fields.Many2one('res.partner', string='Driver', help="Name of the Driver",
                                domain=[('is_driver', '=', True)])
    driver_mobile = fields.Char(string="Driver Ph No:", related='driver_id.phone', readonly=False)
    journey_id = fields.Many2one('journey.plan', string='Journey')
    trailer_no = fields.Char(string='Trailer No')
    trailer = fields.Char(string='Trailer')
    is_available = fields.Boolean(default=False)

    def action_release(self):
        for rec in self:
            state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
            rec.vehicle_id.state_id = state.id
            self.is_available = True

    @api.onchange('vehicle_id')
    def onchange_vehicle_id(self):
        """Responsible driver of the Vehicle will be added in Driver"""
        self.driver_id = self.vehicle_id.driver_id.id
        state = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
        domain = self.env['fleet.vehicle'].search([('state_id', '=', state.id)]).ids
        return {
            'domain': {
                'vehicle_id': [('id', 'in', domain)]
            }
        }

    @api.onchange('vehicle_no')
    def onchange_vehicle_no(self):
        """Vehicle number will be added inside the Vehicle"""
        self.vehicle_id.license_plate = self.vehicle_no

    @api.onchange('driver_mobile')
    def onchange_driver_mobile(self):
        """Driver number will be added inside the Driver"""
        self.driver_id.phone = self.driver_mobile


class RestingDetail(models.Model):
    _name = 'resting.detail'
    _description = 'Stop/Resting locations'

    stop_journey_location_id = fields.Many2one('journey.location', string="Stops")
    stop_location_id = fields.Many2one('res.country.state', string="Stops")
    arrival_time = fields.Datetime(string="Arrival Time")
    hours_spent = fields.Float(string="Resting Time")
    journey_id = fields.Many2one('journey.plan', string='Journey')
    route_plan_id = fields.Many2one('route.plan', string='Route Plan', copy=True)
    departure_time = fields.Datetime(string="Departure Time", compute="compute_departure_time")
    sleep = fields.Char(string="Resting place", help="Resting place - Motel Name,Cab,Other Specify")
    rest_bool = fields.Boolean(string="Rest - Tick")

    @api.depends('arrival_time','hours_spent')
    def compute_departure_time(self):
        for record in self:
            if record.arrival_time and record.hours_spent:
                resting_time = timedelta(hours=record.hours_spent)
                record.departure_time = record.arrival_time + resting_time
            else:
                record.departure_time = False


class PassengerDetail(models.Model):
    _name = 'passenger.detail'

    company_id = fields.Many2one('res.company', string="Organization", help='company',
                                 default=lambda self: self.env.company)
    journey_id = fields.Many2one('journey.plan', string='Journey')
    partner_id = fields.Many2one('res.partner', string='Customer', help="Name of the Customer", required=True,
                                 compute='_compute_partner_id')
    passenger_id = fields.Many2one('res.partner', string="Passenger")
    passenger_name = fields.Char(string="Passenger")
    note = fields.Text(string="Description")

    @api.depends('journey_id.partner_id')
    def _compute_partner_id(self):
        self.partner_id = False
        for rec in self:
            if rec.journey_id.partner_id:
                rec.partner_id = rec.journey_id.partner_id.id


class JourneyCompletionDetail(models.Model):
    _name = 'journey.completion'

    journey_id = fields.Many2one('journey.plan', string='Journey')
    vehicles_ids = fields.Many2many(related='journey_id.selected_vehicle_ids')
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Info', help='Info of the Vehicle')
    driver_id = fields.Many2one('res.partner', string='Driver', help="Name of the Driver",
                                domain=[('is_driver', '=', True)])
    date_out = fields.Datetime(string="Vehicle Departure Date", default=fields.datetime.now())
    date_in = fields.Datetime(string="Vehicle Arrival Date")
    total_time = fields.Float(string='Hours Taken')
    km_in = fields.Float(string="KMS (Arrival)")
    km_out = fields.Float(string="KMS (Departure)")

    # total_qty = fields.Integer(string="Total Qty")
    # total_amount = fields.Integer(string="Total Amount")

    @api.onchange('date_in', 'date_out')
    def onchange_dates(self):
        if self.date_in and self.date_out and self.date_in < self.date_out:
            raise UserError("Date In should be greater than Date Out")

    @api.onchange('vehicles_ids')
    def onchange_vehicle_ids(self):
        return {
            'domain': {
                'vehicle_id': [
                    ('id', 'in', self.vehicles_ids.ids)
                ]
            }
        }
