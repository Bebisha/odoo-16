from datetime import timedelta

from lxml import etree
import simplejson

from odoo import models, fields, api, _
from odoo.addons.base.models.res_partner import _tz_get
from odoo.exceptions import UserError


class KGEventsBooking(models.Model):
    _name = 'kg.events.bookings'
    _description = 'Events Bookings'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    @api.model
    def default_get(self, fields_list):
        result = super().default_get(fields_list)
        if 'date_begin' in fields_list and 'date_begin' not in result:
            now = fields.Datetime.now()
            # Round the datetime to the nearest half hour (e.g. 08:17 => 08:30 and 08:37 => 09:00)
            result['date_begin'] = now.replace(second=0, microsecond=0) + timedelta(minutes=-now.minute % 30)
        if 'date_end' in fields_list and 'date_end' not in result and result.get('date_begin'):
            result['date_end'] = result['date_begin'] + timedelta(days=1)
        return result

    name = fields.Char(string='Event Booking', translate=True, required=True)
    date_begin = fields.Datetime(string='Start Date', required=True, tracking=True)
    date_end = fields.Datetime(string='End Date', required=True, tracking=True)
    date_tz = fields.Selection(_tz_get, string='Timezone', required=True,
                               compute='_compute_date_tz', precompute=True, readonly=False, store=True)
    event_type_id = fields.Many2one('event.type', string='Template', ondelete='set null')
    preference = fields.Selection([('food', 'With Food'),
                                   ('non', 'Non Food'),
                                   ('beverage', 'Food With Beverages'),
                                   ], string='Preference')
    package_id = fields.Many2one('event.packages')
    hall_id = fields.Many2many('event.halls')
    tag_ids = fields.Many2many('event.tag', string="Tags")
    company_id = fields.Many2one(
        'res.company', string='Company', change_default=True,
        default=lambda self: self.env.company,
        required=False)
    organizer_id = fields.Many2one(
        'res.partner', string='Organizer', tracking=True,
        default=lambda self: self.env.company.partner_id,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    user_id = fields.Many2one(
        'res.users', string='Responsible', tracking=True,
        default=lambda self: self.env.user)
    address_id = fields.Many2one(
        'res.partner', string='Venue', default=lambda self: self.env.company.partner_id.id,
        tracking=True, domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    seats_limited = fields.Boolean('Limit Attendees', required=True, compute='_compute_seats_limited',
                                   precompute=True, readonly=False, store=True)
    venue_id = fields.Many2one('res.partner',string='Venue/Location')
    auto_confirm = fields.Boolean(
        'Automatically Confirm Registrations', default=True,
        help="Events and registrations will automatically be confirmed "
             "upon creation, easing the flow for simple events.")
    seats_max = fields.Integer(
        string='Maximum Attendees',
        compute='_compute_seats_max', readonly=False, store=True,
        help="For each event you can define a maximum registration of seats(number of attendees), above this numbers the registrations are not accepted.")

    state = fields.Selection(
        selection=[('draft', 'Draft'), ('confirm', 'Confirmed'), ('cancel', 'Cancelled')],
        string='Status', required=True, readonly=True, copy=False, tracking=True, default='draft')
    is_confirm = fields.Boolean(string='Is Confirm', default=False)
    is_cancel = fields.Boolean(string='Is Cancel', default=False)
    lunch = fields.Boolean(string='Lunch(10:00AM - 04:00PM)', default=False)
    dinner = fields.Boolean(string='Dinner(07:00PM - 11:55PM)', default=False)

    event_id = fields.Many2one('event.event', string='Event')
    pax_no = fields.Integer(string='No of Pax')
    guest_event_type = fields.Selection([('party', 'Party'),
                                         ('event', 'Event'),
                                         ('club_event', 'Club Event'),
                                         ], string='Type of Event')


    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['kg.events.bookings'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise UserError(_('Booking Event Name Should Be Unique'))

    @api.depends('event_type_id')
    def _compute_date_tz(self):
        for event in self:
            if event.event_type_id.default_timezone:
                event.date_tz = event.event_type_id.default_timezone
            if not event.date_tz:
                event.date_tz = self.env.user.tz or 'UTC'

    @api.depends('event_type_id')
    def _compute_seats_limited(self):
        """ Update event configuration from its event type. Depends are set only
        on event_type_id itself, not its sub fields. Purpose is to emulate an
        onchange: if event type is changed, update event configuration. Changing
        event type content itself should not trigger this method. """

        for event in self:
            if event.event_type_id.has_seats_limitation != event.seats_limited:
                event.seats_limited = event.event_type_id.has_seats_limitation
            if not event.seats_limited:
                event.seats_limited = False

    @api.depends('event_type_id')
    def _compute_seats_max(self):
        """ Update event configuration from its event type. Depends are set only
        on event_type_id itself, not its sub fields. Purpose is to emulate an
        onchange: if event type is changed, update event configuration. Changing
        event type content itself should not trigger this method. """
        for event in self:
            if not event.event_type_id:
                event.seats_max = event.seats_max or 0
            else:
                event.seats_max = event.event_type_id.seats_max or 0

    def button_booking_confirm(self):
        events_vals = {
            'name': self.name,
            'date_begin': self.date_begin,
            'date_end': self.date_end,
            'date_tz': self.date_tz,
            'event_type_id': self.event_type_id.id,
            'preference': self.preference,
            'package_id': self.package_id.id,
            'hall_id': self.hall_id.ids,
            'tag_ids': self.tag_ids.ids,
            'company_id': self.company_id.id,
            'organizer_id': self.organizer_id.id,
            'user_id': self.user_id.id,
            'address_id': self.address_id.id,
            'seats_limited': self.seats_limited,
            'auto_confirm': self.auto_confirm,
            'seats_max': self.seats_max,
            # 'venue_id':self.venue_id.id,
            'lunch':self.lunch,
            'dinner':self.dinner,
            'pax_no':self.pax_no,
        }

        if self.package_id:
            events_vals['package_ids'] = [(6, 0, self.package_id.item_ids.ids)]
        if not self.event_id:
            event_create = self.env['event.event'].sudo().create(events_vals)
            self.event_id = event_create.id
        self.is_confirm = True
        self.write({'state': 'confirm'})

    def button_booking_cancel(self):
        if self.event_id:
            stage_sec_id = self.env['event.stage'].search([('pipe_cancel', '=', True)], limit=1)
            self.event_id.stage_id = stage_sec_id.id
        self.is_confirm = True
        self.is_cancel = True
        self.write({'state': 'cancel'})

    def action_open_events(self):
        return {
            'name': 'Event Form',
            'domain': [('id', '=', self.event_id.id)],
            'context': {},
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'current',
            'res_id': self.event_id.id,
            'res_model': 'event.event',
            'type': 'ir.actions.act_window'
        }

    @api.model
    def get_website_values(self, event_type):
        if event_type:
            type_id = self.env['event.type'].sudo().search([('id', '=', event_type)])
            return {'preference': type_id.preference

                   }

    @api.model
    def get_halls_allowed_pax(self,selectedHallIds):
        if selectedHallIds:
            halls_ids = self.env['event.halls'].sudo().search([('id','in',selectedHallIds)])
            if halls_ids:
                max_allowed =sum(halls_ids.mapped('max_allowed'))
                return {'max_allowed': max_allowed,}



class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_venue = fields.Boolean(string='Venue')
