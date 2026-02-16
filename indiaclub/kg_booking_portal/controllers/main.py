from urllib.parse import unquote_plus

import pytz
from lxml.html.builder import DT

from odoo import http, fields
from odoo.http import request
from datetime import date, datetime, timedelta, time

from dateutil.relativedelta import relativedelta
from babel.dates import format_datetime, format_date, format_time
from odoo.tools.misc import babel_locale_parse, get_lang
from odoo.tools.misc import formatLang, format_date, get_lang

from odoo.exceptions import UserError
# from pytz import timezone
import operator
# from odoo.tools import plaintext2html, DEFAULT_SERVER_DATETIME_FORMAT as dtf
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DT
from odoo.tools import plaintext2html, DEFAULT_SERVER_DATETIME_FORMAT as dtf


class JsonResponse:
    pass


class WebsiteForm(http.Controller):

    @http.route(['/court/booking'], type='http', auth="user", website=True, sitemap=True)
    def court_booking(self, **post):
        if request.env.user:
            user = request.env.user


            activities = request.env['sports.activity'].sudo().search([('show_in_booking_portal', '=', True)])
            values = {}
            ref_date = datetime.utcnow()

            has_group = user.has_group("kg_booking_portal.booking_extension_user")
            print(user.partner_id,'associate_member')

            appt_tz = request.env['ir.config_parameter'].sudo().get_param('kg_booking.booking_timezone')
            appt_tz = pytz.timezone(appt_tz)
            ref_tz_apt_type = ref_date.astimezone(appt_tz)
            today = ref_tz_apt_type.date()
            max_date = ref_tz_apt_type + relativedelta(days=15)

            partner = request.env.user.partner_id.id
            booking_obj = request.env['member.approval'].sudo().search([('member_id', '=', partner)])
            data = request.env['sale.order'].sudo().search([('booking_id', 'in', booking_obj.ids)])
            booking_inv = data.mapped('invoice_ids')
            booking_pays = data.mapped('payment_id')
            sale_without_payment = data.filtered(lambda order: not order.invoice_ids and order.state != 'cancel')
            booking_pay = data.payment_id

            if any(inv.payment_state not in ['paid', 'in_payment'] and inv.state != 'cancel' for inv in booking_inv):
                pending_invoices = True
            elif sale_without_payment:
                pending_invoices = True
            else:
                pending_invoices = False

            if has_group:
                values.update({'activities': activities,
                               'today': today,
                               'pending_invoices': pending_invoices
                               })
            else:
                values.update({'activities': activities,
                               'today': today,
                               'max_date': max_date.date(),
                               'pending_invoices': pending_invoices
                               })
            return request.render("kg_booking_portal.court_booking_portal_form", values)
        else:
            return request.redirect('/web/login')

    @http.route(['/court/show/availability'], type='json', auth="user", website=True, sitemap=True)
    def court_show_availability(self, **post):
        activity = request.env['sports.activity'].sudo().browse(int(post.get('activity_id')))
        booking_date = post.get('date')
        values = {}
        values.update({'activity': activity.id,
                       'booking_date': booking_date,
                       })
        return values

    def tz_datetime(self, year, month, day, hour, minute):
        tz = pytz.timezone(request.env.context.get('tz') or 'UTC')

        return tz.localize(datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @http.route(['/court/booking/submit'], type='http', auth="user", website=True, sitemap=True)
    def court_booking_submit(self, **kwargs):
        is_need_warning = False
        user = request.env.user
        partner_dep = request.env.user.partner_id.id

        member = request.env['res.partner'].sudo().browse(partner_dep)
        if member.membership_validity:
            if member.membership_validity < fields.Date.today():
                warning_message = 'Your membership has expired. Please renew your membership to continue.'
                return request.render('kg_booking_portal.court_renewal_no', {'warning_message': warning_message})

        has_group = user.has_group("kg_booking_portal.booking_extension_user")
        activity = request.env['sports.activity'].sudo().browse(int(kwargs.get('activity')))
        booking_date = datetime.strptime(kwargs['booking_date'], DT)
        slots = request.env['sports.slot'].search([('sports_id', '=', activity.id)]).sorted('from_time')
        court_val = slots.mapped('court_id').mapped('name')
        courts = slots.mapped('court_id')
        BookingObj = request.env['member.approval'].sudo()
        today = date.today()
        today_time = datetime.now()
        booking_data = {}
        slot_pending = []
        court_pending = []
        time_now = today_time.hour
        tz = request.env['ir.config_parameter'].sudo().get_param('kg_booking.booking_timezone')
        dt = datetime.now(pytz.timezone(tz))
        current_date_time = dt.strftime("%d/%m/%Y %H:%M:%S")
        date_time_current = datetime.strptime(current_date_time, '%d/%m/%Y %H:%M:%S')
        mid_day = today_time.replace(hour=12, minute=0, second=0)
        if today_time < mid_day:
            max_date = mid_day + relativedelta(days=15)
        else:
            max_date = mid_day + relativedelta(days=15)
        courtss = request.env['sports.court'].search([('id', 'in', courts.ids)], order="name asc")
        for court in courtss:
            for slot in slots:

                court_list = []
                booking_id = BookingObj.sudo().search(
                    [('state', 'not in', ['cancel', 'expire']), ('court_id', '=', court.id),
                     ('slot_id.slot', '=', slot.slot),
                     ('date_from', '=', booking_date)])

                float_value = slot.from_time
                time_delta = timedelta(hours=int(float_value),
                                       minutes=int((float_value % 1) * 60))
                datetime_obj = datetime(1, 1, 1) + time_delta
                time_obj = datetime_obj.time()
                print('request.env.user.partner_id.id',type(request.env.user.partner_id.id))
                slot_date = datetime.combine(booking_date, time_obj)
                prev_bookings = request.env['member.approval'].sudo().search(
                    [('sports_activity', '=', activity.id), ('state', '!=', 'cancel'),
                     ('member_id', '=', request.env.user.partner_id.id)]).filtered(
                    lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)
                prev_bookings_dep = request.env['member.approval'].sudo().search(
                    [('sports_activity', '=', activity.id), ('state', '!=', 'cancel'),
                     ('member_id', '=', request.env.user.partner_id.parent_id.id)]).filtered(
                    lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)
                partner_dep = request.env.user.partner_id.id
                print(partner_dep,'partner_dep')

                partner_id = request.env['res.partner'].sudo().search([('parent_id', '=', partner_dep)])
                prev_bookings_new = request.env['member.approval'].sudo().search(
                    [('sports_activity', '=', activity.id), ('state', '!=', 'cancel'),
                     ('member_id', 'in', partner_id.ids)]).filtered(
                    lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)
                is_blocked = request.env['court.blocking'].sudo()._check_availability(booking_date.date(), court.id,
                                                                                      slot.id)
                is_out_of_time = date_time_current > slot_date or prev_bookings or prev_bookings_dep or prev_bookings_new
                is_receptionist = request.env.user.has_group('kg_membership.group_receptionist')

                if prev_bookings or prev_bookings_dep or prev_bookings_new:
                    is_need_warning = True

                if booking_id:
                    if is_blocked:
                        content = 'Blocked'
                        add_class = ' ts-blocked-book'
                    else:
                        content = 'Booked'
                        class_add = 'ts-booked'

                        court_list.append({
                            'status': 'approved',
                            'booking_id': booking_id,
                            'court': court,
                            'slot': slot,
                            'content': content,
                            'is_blocked': is_blocked,
                            'class': class_add,
                        })
                else:
                    if is_receptionist:
                        if court.id not in slot.court_id.ids:
                            content = 'Unavailable'
                            class_add = ' ts-blocked'
                        elif is_out_of_time:
                            content = 'Unavailable'
                            class_add = 'ts-blocked'
                        elif is_blocked:
                            content = 'Unavailable'
                            class_add = ' ts-blocked'
                        else:
                            content = 'Available'
                            class_add = 'ts-blocked'
                    else:
                        if court.id not in slot.court_id.ids:
                            content = 'Unavailable'
                            class_add = ' ts-blocked'
                        elif is_out_of_time:
                            content = 'Unavailable'
                            class_add = 'ts-blocked'
                        elif is_blocked:
                            content = 'Unavailable'
                            class_add = ' ts-blocked'
                        else:
                            content = 'Available'
                            class_add = 'ts-available'

                    court_list.append({
                        'status': 'pending',
                        'court': court,
                        'slot': slot,
                        'slot_name': court.name,
                        'content': content,
                        'is_blocked': is_blocked,
                        'class': class_add,
                    })
                    if court not in court_pending:
                        court_pending.append(court)
                    if slot not in slot_pending:
                        slot_pending.append(slot)

                if slot.slot not in booking_data:
                    booking_data[slot.slot] = court_list
                else:
                    booking_data[slot.slot].append(court_list[0])

        values = {}
        if has_group:
            values.update({'activity': activity,
                           'court_val': sorted(court_val),
                           'user': request.env.user.partner_id.name,
                           'booking_date': booking_date,
                           'available_slots': slot_pending,
                           'available_courts': court_pending,
                           'slots': slots,
                           'courts': courts,
                           'today': today,
                           'date': kwargs['booking_date'],
                           'booking_data': booking_data,
                           'is_need_warning': is_need_warning,
                           })
        else:
            values.update({'activity': activity,
                           'court_val': sorted(court_val),
                           'user': request.env.user.partner_id.name,
                           'booking_date': booking_date,
                           'available_slots': slot_pending,
                           'available_courts': court_pending,
                           'slots': slots,
                           'courts': courts,
                           'today': today,
                           'max_date': max_date.date(),
                           'date': kwargs['booking_date'],
                           'booking_data': booking_data,
                           'is_need_warning': is_need_warning,
                           })
        return request.render("kg_booking_portal.court_availability_form", values)

    @http.route('/court/booking/confirm', type='http', auth="user", website=True)
    def court_booking_confirm_form(self, **post):
        slot = post.get('slot_selected', False)
        court = post.get('court_selected', False)
        activity = post.get('activity', False)
        booking_date = post.get('booking_date', False)
        if slot and court:
            slot_id = request.env['sports.slot'].sudo().browse(int(slot))
            court_id = request.env['sports.court'].sudo().browse(int(court))
            activity_id = request.env['sports.activity'].sudo().browse(int(activity))
            values = {
                'user': request.env.user,
                'slot': slot_id,
                'court': court_id,
                'activity': activity_id,
                'booking_date': date.today(),
                'date_from': booking_date,
                'date_to': booking_date,
            }
            return request.render('kg_booking_portal.court_booking_confirm_form', values)

    def website_get_datetime(self, slot, dt1, dt2):
        if slot:
            sports_slot = request.env['sports.slot'].sudo().browse(int(slot))
            slot_time = timedelta(hours=float(sports_slot.from_time))
            slot_time_to = timedelta(hours=float(sports_slot.to_time))
            slot1 = str(slot_time)
            slot2 = str(slot_time_to)
            datefrom = dt1
            dateto = dt2
            s1 = datefrom + ' ' + slot1
            s2 = dateto + ' ' + slot2
            return s1, s2

    @http.route('/court/booking/create', type='json', auth="user", website=True)
    def court_booking_review_form(self, **post):
        datetime_from, datetime_to = self.website_get_datetime(post.get('slot_id', False), post.get('date_from', False),
                                                               post.get('date_to', False))
        dat1 = datetime.strptime(datetime_from, '%Y-%m-%d %H:%M:%S')
        date1 = dat1 + timedelta(hours=-4)

        dt_from = self.tz_datetime(dat1.year, dat1.month, dat1.day,
                                   dat1.hour, dat1.minute)

        dat2 = datetime.strptime(datetime_to, '%Y-%m-%d %H:%M:%S')
        date2 = dat2 + timedelta(hours=-4)
        dt_to = self.tz_datetime(dat2.year, dat2.month, dat2.day,
                                 dat2.hour, dat2.minute)
        from_date_new = datetime.strptime(str(dt_from.date()), "%Y-%m-%d")
        to_date_new = datetime.strptime(str(dt_to.date()), "%Y-%m-%d")

        tz_d = request.env['ir.config_parameter'].sudo().get_param('kg_booking.booking_timezone')

        target_tz = pytz.timezone(tz_d)

        BookingObj = request.env['member.approval'].sudo()
        booking_id = BookingObj.sudo().search(
            [('state', 'not in', ['cancel', 'expire']), ('court_id', '=', int(post.get('court_id', False))),
             ('slot_id', '=', int(post.get('slot_id', False))),
             ('date_from', '=', from_date_new.date())])
        if booking_id:
            return request.render('kg_booking_portal.court_booking_failed', {'error': "Already Booked For this Slot."})
        booking_vals = {
            'member_id': request.env.user.partner_id.id,
            'sports_activity': int(post.get('activity_id', False)),
            'court_id': int(post.get('court_id', False)),
            'slot_id': int(post.get('slot_id', False)),
            'booking_date': datetime.now(),

            'datetime_from': date1,
            'datetime_to': date2,
        }
        try:
            booking_id = request.env['member.approval'].sudo().create(booking_vals)
            booking_id._portal_ensure_token()
            booking_id.update({'date_from': from_date_new.date(),
                               'date_to': to_date_new.date()})
            values = {}
            values.update({'access_token': booking_id.access_token,
                           })
            booking_id.action_schedule_activity()
            return values
        except UserError as e:
            return request.render('kg_booking_portal.court_booking_failed', {'error': e})

    @http.route('/court/booking/final_submit', type='http', auth="user", website=True)
    def court_booking_submit_action(self, **post):
        partner = request.env.user.partner_id.id
        booking_obj = request.env['member.approval'].sudo().search([('member_id', '=', partner)])
        data = request.env['sale.order'].sudo().search([('booking_id', 'in', booking_obj.ids)])
        booking_inv = data.mapped('invoice_ids')
        booking_pays = data.mapped('payment_id')
        sale_without_payment = data.filtered(lambda order: not order.invoice_ids and order.state != 'cancel')
        booking_pay = data.payment_id

        if any(inv.payment_state not in ['paid', 'in_payment'] and inv.state != 'cancel' for inv in booking_inv):
            pending_invoices = True
        elif sale_without_payment:
            pending_invoices = True
        else:
            pending_invoices = False
        if pending_invoices:
            return request.render('kg_booking_portal.court_pending_invoices')
        else:
            booking_id = request.env['member.approval'].sudo().search(
                [('access_token', '=', str(post.get('access_token')))])
            if booking_id:
                return request.render('kg_booking_portal.court_booking_thank_you', {'booking': booking_id})

    @http.route(['/booking/booking/cancel'], type='http', auth="user", website=True)
    def portal_booking_court_cancel(self, **kw):
        access_token = kw.get('access_token')
        token = kw.get('token')
        sports_booking = request.env['member.approval'].sudo().search(
            [('access_token', '=', kw.get('access_token')), ('state', 'not in', ['cancel', 'show', 'completed'])])
        try:
            if sports_booking:
                sports_booking.sudo().action_cancel()
                return request.render('kg_booking_portal.court_booking_canceled', {'booking': sports_booking})
            else:
                return request.render('kg_booking_portal.court_booking_not_found')
        except UserError as e:
            return request.render('kg_booking_portal.court_booking_failed', {'error': e})
