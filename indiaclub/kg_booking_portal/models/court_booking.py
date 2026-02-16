# -*- coding: utf-8 -*-
import calendar

from datetime import timedelta, date, datetime

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError, UserError


# Find week from date field
def get_week(date):
    start_of_week = date - timedelta(days=date.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    return {
        'start_of_week': start_of_week,
        'end_of_week': end_of_week
    }


class CourtBooking(models.Model):
    _name = 'court.booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Court Booking'
    _order = 'booking_date desc, id desc'

    name = fields.Char(string='Name', default=lambda self: _('New'), required=True)
    partner_id = fields.Many2one('res.partner', string='Booked By', default=lambda self: self.env.user.partner_id.id,
                                 required=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    booking_date = fields.Date(string='Date', default=fields.Date.context_today, required=True, tracking=True)
    court_id = fields.Many2one('tennis.court', string='Court', required=True, tracking=True)
    slot_id = fields.Many2one('tennis.slot', string='Time Slot', required=True, tracking=True)
    tennis_type = fields.Selection([
        ('singles', 'Singles'),
        ('doubles', 'Doubles')
    ], string='Type', default='singles', required=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('allocated', 'Allocated'),
        ('cancel', 'Cancelled')
    ], default='draft', copy=False, required=True, tracking=True)
    amount = fields.Monetary('Total Fee', currency_field='currency_id')
    is_coaching = fields.Boolean(string='Coaching', default=False)
    member_lines = fields.One2many(comodel_name='tennis.booking.member.line', inverse_name='booking_id',
                                   string='Member Bookings', copy=True, tracking=True, )

    guest_lines = fields.One2many(comodel_name='tennis.booking.guest.line', inverse_name='booking_id',
                                  string='Guest Bookings', copy=True, tracking=True)

    @api.constrains('booking_date', 'court_id', 'slot_id')
    def _constrains_booking_date(self):
        bookings = self.search_count([('booking_date', '=', self.booking_date), ('court_id', '=', self.court_id.id),
                                      ('slot_id', '=', self.slot_id.id), ('id', '!=', self.id),
                                      ('state', '!=', 'cancel')])
        if bookings:
            raise UserError(_("%s is already booked.\n Time Slot: %s\nDate: %s") % (
                self.court_id.name, self.slot_id.name, self.booking_date))

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('tennis.booking') or _('New')
        res = super(CourtBooking, self).create(vals)
        if res.partner_id.age and res.partner_id.age < 14:
            raise UserError(_("Only Over 14 year old member is allowed to book courts."))
        # res.validation_peak_time()
        # res.check_existing_tennis()
        is_blocked = self.env['tennis.blocking'].sudo()._check_availability(res.booking_date, res.court_id.id,
                                                                            res.slot_id.id)
        if is_blocked:
            raise UserError(_("Court '%s' and slot '%s' is blocked.") % (res.court_id.name, res.slot_id.name))
        return res

    def write(self, vals):
        res = super(CourtBooking, self).write(vals)
        if self.state != 'cancel':
            bookings = self.search_count(
                [('partner_id', '=', self.partner_id.id), ('state', '!=', 'cancel'), ('id', '!=', self.id),
                 ('booking_date', '=', self.booking_date)])
            if bookings:
                raise UserError(_('Booking already exists.'))
            if self.partner_id.age and self.partner_id.age < 14:
                raise UserError(_("Only Over 14 year old member is allowed to book courts."))
            # self.validation_peak_time()
            # self.check_existing_tennis()
            is_blocked = self.env['tennis.blocking'].sudo()._check_availability(self.booking_date, self.court_id.id,
                                                                                self.slot_id.id)
            if is_blocked:
                raise UserError(_("Court %s and slot %s is blocked."))
        return res

    def unlink(self):
        if self.state not in ('draft', 'cancel'):
            raise UserError(_("You cannot delete a booking which is not in Draft or Cancelled"))
        return super(CourtBooking, self).unlink()

    def check_existing_tennis(self):
        week = get_week(self.booking_date)
        week_start = week.get('start_of_week')
        week_end = week.get('end_of_week')
        bookings = self.search([('partner_id', '=', self.partner_id.id), ('id', '!=', self.id)])
        existing_bookings = bookings.filtered(lambda l: l.booking_date == self.booking_date)
        if existing_bookings:
            raise UserError(
                _("Member '%s' has already booked for date '%s'") % (self.partner_id.name, self.booking_date))
        week_bookings = bookings.filtered(lambda x: week_start <= x.booking_date <= week_end)
        if len(week_bookings) >= 4:
            raise UserError(_("Member '%s' has already booked 4 slot for the week") % self.partner_id.name)
        if week_bookings:
            next_book_day = week_bookings[-1].booking_date + timedelta(days=1)
            previous_book_day = week_bookings[-1].booking_date + timedelta(days=-1)
            existing_tennis_next = bookings.filtered(lambda l: l.booking_date in (next_book_day, previous_book_day))
            if existing_tennis_next:
                raise UserError(
                    _("You Cannot Book Slot in a row."))
        players = []
        for book in self.search([('booking_date', '=', self.booking_date)]):
            players.append(book.partner_id.id)
        duplicate_member = set([x for x in players if players.count(x) > 2])
        if duplicate_member:
            raise UserError(
                _('%s: This person reached the maximum booking per day.You can not book the court more than 2 times.'))

    def validation_peak_time(self):
        peak_slots = self.env['tennis.slot'].search([('peak_time', '=', True)]).ids
        today = fields.Date.today()
        week_start = today - timedelta(days=today.weekday())
        partners = self.line_ids.mapped('partner_id')
        today_time = fields.Datetime.now()
        middle_day_time = today_time.replace(hour=12, minute=0, second=0, microsecond=0)
        less_than_twelve = today_time <= middle_day_time
        normal_day = today not in self.env['tennis.holiday'].search([]).mapped('holiday_date')
        for partner in partners:
            booking_ids = self.env['tennis.booking.member.line'].search(
                [('partner_id', '=', partner.id),
                 ('state', 'not in', ('draft', 'cancel')),
                 ('booking_date', '>=', week_start)])
            peak_booking_ids = booking_ids.filtered(
                lambda l: l.court_id.club_court and l.slot_id.id in peak_slots and calendar.day_name[
                    l.booking_date.weekday()] != 'Friday' and less_than_twelve and normal_day)
            member_only_bookings = peak_booking_ids.filtered(
                lambda l: l.partner_id.id == l.booking_id.partner_id.id and l.booking_date == today)
            if len(member_only_bookings) > 1:
                raise UserError(_('You can book 1 Hour per day in Peak Time.'))
            else:
                if len(peak_booking_ids.filtered(lambda l: l.booking_date == today)) > 2:
                    raise UserError(_('You can play maximum 2 Hours per day in Peak Time.'))
            total_hours = len(peak_booking_ids)
            if total_hours > 4:
                raise UserError(
                    _('Your weekly quota for peak time (Saturday to Thursday 05:00pm to 09:00pm) is over.'))

    def action_allocate(self):
        self.write({
            'state': 'allocated'
        })

    def action_cancel(self):
        if (self.booking_date < date.today()) and self._context.get('from_portal', False):
            raise UserError(_("You cannot cancel a previous booking."))
        # now = datetime.now()
        # diff_days = now - self.booking_date
        # days, seconds = diff_days.days, diff_days.seconds
        # hours = days * 24 + seconds // 3600
        # if hours > 1:
        #     raise UserError(
        #         _("You cannot cancel the booking as it's been more than 1 hour since hou have been booked."))
        self.write({
            'state': 'cancel'
        })
    # @api.model
    # def get_portal_data(self):


class TennisBookingMemberLine(models.Model):
    _name = 'tennis.booking.member.line'
    _description = 'Tennis Booking Members'
    _order = 'booking_date desc, id desc'

    booking_date = fields.Date(string='Date', related='booking_id.booking_date')
    partner_id = fields.Many2one('res.partner', string='Player', required=True)
    state = fields.Selection(related='booking_id.state')
    description = fields.Char('description')
    booking_id = fields.Many2one('tennis.booking', 'Booking', required=True, ondelete='cascade', )


class TennisBookingGuestLine(models.Model):
    _name = 'tennis.booking.guest.line'
    _description = 'Tennis Booking Guests'
    _order = 'booking_date desc, id desc'

    booking_date = fields.Date(string='Date', related='booking_id.booking_date')
    guest_id = fields.Many2one('tennis.guest', string='Guest', required=True)
    state = fields.Selection(related='booking_id.state')
    description = fields.Char('description')
    booking_id = fields.Many2one('tennis.booking', 'Booking', required=True, ondelete='cascade', )

