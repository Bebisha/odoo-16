import base64

from odoo import http
from odoo.http import request
import datetime
from datetime import date, timedelta, time

from odoo.tools.safe_eval import pytz


class CourtBookingForm(http.Controller):
    @http.route(['/court_booking/form'], type='http', auth="user", website=True)
    def court_booking_form(self, **kw):
        partner = request.env['res.partner'].sudo().search([('free_member', '=', True)])
        slots = request.env['sports.slot'].sudo().search([])
        activity = request.env['sports.activity'].sudo().search([])
        court = request.env['sports.court'].sudo().search([])
        company = request.env['res.company'].sudo().search([])
        return request.render("kg_booking.website_court_booking", {'partners':partner,
                                                                   'slots':slots,
                                                                   'activity':activity,
                                                                   'courts':court,
                                                                   'company':company})

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = request.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)
        return tz.localize(datetime.datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @http.route(['/court_booking/form/submit'], type='http', auth="user", website=True)
    def court_booking_form_submit(self, **kw):
        if kw.get('booking_date') and kw.get('datetime_from') and kw.get('datetime_to'):
            book_dt = kw.get('booking_date')
            book_dt1 = datetime.datetime.strptime(book_dt, '%Y-%m-%dT%H:%M')
            book_date = self.tz_datetime(book_dt1.year, book_dt1.month, book_dt1.day,
                                book_dt1.hour, book_dt1.minute)
            date_from =kw.get('datetime_from')
            dat1 = datetime.datetime.strptime(date_from, '%Y-%m-%dT%H:%M')
            dt_from = self.tz_datetime(dat1.year, dat1.month, dat1.day,
                                    dat1.hour, dat1.minute)
            date_to =kw.get('datetime_to')
            dat2 = datetime.datetime.strptime(date_to, '%Y-%m-%dT%H:%M')
            dt_to = self.tz_datetime(dat2.year, dat2.month, dat2.day,
                                    dat2.hour, dat2.minute)

            values = {'member_id': kw.get('member_id'),
                      'email':kw.get('email'),
                      'company_id':kw.get('company_id'),
                      'court_id':kw.get('court_id'),
                      'sports_activity':kw.get('sports_activity'),
                      'gsm':kw.get('gsm'),
                      'gender':kw.get('gender'),
                      'date_from':kw.get('date_from'),
                      'date_to':kw.get('date_to'),
                      'slot_id':kw.get('slot_id'),
                      'booking_date': book_date,
                      'membership_no':kw.get('membership_no'),
                      'datetime_from':dt_from,
                      'datetime_to':dt_to,
                      }

            booking_id=request.env['member.approval'].sudo().create(values)
        return request.render("kg_booking.tmp_court_booking_submit", {'ref_id': booking_id.name})