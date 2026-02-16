from odoo import fields, models, api, _
from dateutil.relativedelta import relativedelta
from datetime import date


class TravelManagement(models.Model):
    _name = "travel.management"
    _description = "Travel management Booking system"
    _order = "travel_date asc"

    name = fields.Char(string='Title',required=True)
    booking_reference = fields.Char(string="Booking Reference", copy=False, index=True, readonly=False,
                                    default=lambda self: _('New'))
    customer_id = fields.Many2one('res.partner', string='Customer', required=True)
    no_of_passengers = fields.Integer(string="No of Passengers", default=1)
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('expired', 'Expired')], string='State',
                             default='draft')
    booking_date = fields.Date(string='Booking Date', default=fields.Date.today)
    travel_date = fields.Date(string='Travel Date')
    expiration_date = fields.Date(string=' Expiration Date', compute="compute_expiration_date")
    source_location = fields.Many2one('res.country', string='Source location')
    destination_location = fields.Many2one('res.country', string='Destination location')
    service_types_id = fields.Many2one('service.types', string="Service Types")

    def action_confirm(self):
        for rec in self:
            rec.state = "confirmed"

    @api.model
    def create(self, vals):
        if vals.get('booking_reference', _('New')) == _('New'):
            vals['booking_reference'] = self.env['ir.sequence'].next_by_code(
                'my_sequence_code') or _('New')
        res = super(TravelManagement, self).create(vals)
        return res

    @api.depends('booking_date')
    def compute_expiration_date(self):
        for rec in self:
            rec.expiration_date = rec.booking_date + relativedelta(days=rec.service_types_id.expiration_period)

    @api.model
    def _cron_expired_booking_state(self):
        today = fields.Date.today()
        expired_record = self.search([("state", '!=', "expired")])
        for rec in expired_record:
            if rec.expiration_date < today:
                rec.state = "expired"
