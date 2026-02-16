from ast import literal_eval

from odoo import http
from odoo.http import request
import datetime
from datetime import date, timedelta, time

from odoo.tools.safe_eval import pytz

class EventBookingForm(http.Controller):

    @http.route(['/event_booking/form'], type='http', auth="user", website=True)
    def event_booking_form(self, **kw):
        event_type = request.env['event.type'].sudo().search([])
        event_halls = request.env['event.halls'].sudo().search([])
        event_packages = request.env['event.packages'].sudo().search([])
        partner = request.env['res.partner'].sudo().search([])
        address_ids = request.env['res.partner'].sudo().search([('is_venue','=',True)])
        today = date.today()
        terms_conditions = request.env['ir.config_parameter'].sudo().get_param('kg_events.terms_conditions_event')
        # user = request.env.context.get('uid')
        has_access = True
        user = request.env.user
        if user.has_group('base.group_user') and not user.has_group('event.group_event_manager'):
            has_access = False

        user = request.env['res.users'].sudo().search([])
        return request.render("kg_events.website_event_booking", {'types':event_type,
                                                                  'halls':event_halls,
                                                                  'packages':event_packages,
                                                                  'organizers':partner,
                                                                  'address_ids':address_ids,
                                                                  'today':today,
                                                                  'has_access':has_access,
                                                                  'terms_conditions': terms_conditions,
                                                                  'users':user})


    def tz_datetime(self, year, month, day, hour, minute):
        # user_tz = request.env.user.tz or pytz.utc
        # tz = pytz.timezone(user_tz)
        tz=pytz.timezone(request.env.context.get('tz') or 'UTC')

        return tz.localize(datetime.datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @http.route(['/event_booking/form/submit'], type='http', auth="user", website=True)
    def event_booking_form_submit(self, **kw):
        dt1= kw.get('date_begin')
        dt2 = kw.get('date_end')
        # dt1= datetime.datetime.strptime(str(dt), "%Y-%m-%d %H:%M:%S")
        dat1 = datetime.datetime.strptime(dt1, '%Y-%m-%dT%H:%M')
        dat2 = datetime.datetime.strptime(dt2, '%Y-%m-%dT%H:%M')
        dt11 = self.tz_datetime(dat1.year, dat1.month, dat1.day,
                                dat1.hour, dat1.minute)
        dt22 = self.tz_datetime(dat2.year, dat2.month, dat2.day,
                                dat2.hour, dat2.minute)
        hall_ids = [int(hall_id) for hall_id in request.httprequest.form.getlist('hall_ids')]
        stage=request.env['event.stage'].sudo().search([('name','=','Booked')], limit=1)
        if kw.get('date_begin') and kw.get('date_end'):
            values = {'name': kw.get('name'),
                      'date_begin': dt11,
                      'date_end': dt22,
                      'event_type_id': kw.get('event_type_id'),
                      'preference': kw.get('preference'),
                      'package_id': kw.get('package_id'),
                      'organizer_id': kw.get('organizer_id'),
                      'user_id': kw.get('user_id'),
                      'lunch': kw.get('lunch'),
                      'dinner': kw.get('dinner'),
                      'pax_no': kw.get('pax'),
                      'hall_id':hall_ids,
                      'stage_id':stage.id,
                      'contact_no': kw.get('contact_no'),
                      'seats_limited': kw.get('seats_limited'),
                      'guest_event_type':kw.get('guest_event_type'),

                      }

            event_booking=request.env['event.event'].sudo().create(values)
            submit_type = kw.get('submit_type')
            if submit_type == 'Submit':
                return request.render("kg_events.tmp_event_booking_submit", {})
            elif submit_type == 'Submit and Pay':
                journal = request.env['account.journal'].sudo().search([('type', 'in', ['bank', 'cash','sale'])], limit=1)
                prod = request.env['ir.config_parameter'].sudo().get_param('kg_events.event_products')
                product = False
                if prod:
                    product = request.env['product.product'].sudo().browse(literal_eval(prod))

                product_price = request.env['ir.config_parameter'].sudo().get_param('kg_events.event_product_price')
                partner = request.env.user.partner_id
                invoice = request.env['account.move'].sudo().create({
                    'move_type': 'out_invoice',
                    'partner_id': partner.id,
                    'invoice_date': date.today(),
                    'journal_id': journal.id,
                    'event_id': event_booking.id,
                    'invoice_line_ids': [
                        (0, 0, {
                            'product_id': product.id if product else False,
                            'name': product.name if product else False,
                            'quantity': 1,
                            'price_unit': product_price
                        })]
                })
                invoice.action_post()
                for hall in event_booking.hall_id:
                    hall.write({'state': 'reserve'})

                return request.redirect(
                    '/my/invoices/%s?access_token=%s' % (invoice.id, invoice._portal_ensure_token()))

        else:
            return request.redirect('/applications/booking/event')