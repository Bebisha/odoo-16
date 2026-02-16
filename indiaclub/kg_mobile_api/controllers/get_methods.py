import functools
import logging
import pytz
from datetime import date, datetime, timedelta
from odoo.exceptions import AccessDenied
import datetime
import base64
from dateutil.relativedelta import relativedelta
import time
from odoo import http, _
from odoo.addons.kg_mobile_api.common import (valid_response, invalid_response, ROUTE_BASE, get_user,
                                              _convert_image_to_base64)
from odoo.exceptions import UserError, MissingError, AccessError
from odoo.http import request
from odoo.tools import float_round, float_is_zero
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DT
from datetime import datetime, timedelta


_logger = logging.getLogger(__name__)


def http_exception_handler(func):
    """Calls the given function by by-passing the error and convert it to a
        json/http response type(dedicated to only http type requests.)"""

    @functools.wraps(func)
    def wrap(self, *args, **kwargs):

        """."""
        _logger.info("Haiii----------------------//////////////")
        try:
            return func(self, *args, **kwargs)
        except (AccessError, MissingError) as e:
            return invalid_response('Access/Missing Error', e, 503, True)
        except (UserWarning, UserError) as e:
            return invalid_response('User Error/Warning', e, 503, True)
        except Exception as e:
            if 'is not present in table' in str(e):
                return invalid_response('Invalid Argument',
                                        'One of the passed values(database ID) is not present in the server.',
                                        503, True)

            return invalid_response('Exception', e, 503, True)

    return wrap


class IndiaClubApiGet(http.Controller):
    """
    This class includes all end-points need to be interacted with external APIs.
    """

    @http_exception_handler
    @http.route(ROUTE_BASE + 'get_sports', type="http", auth="user", methods=["GET"], csrf=False)
    def get_sports(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        """returns list of sports"""
        # user_id = get_user(payload.get('user_id', False))
        activity_id = payload.get('activity_id', False)
        if activity_id:
            games = request.env['sports.activity'].sudo().browse(int(activity_id))
        else:
            # games = request.env['sports.activity'].sudo().search([])
            games = request.env['sports.activity'].sudo().search([('show_in_booking_portal', '=', True)])

        part = []
        for i in games:
            base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
            binary_url = str(base_url) + '/web/image?model=sports.activity&id=' + str(i.id) + '&field=image_1920'
            part.append({
                'id': i.id or 0,
                'sequence': i.sequence or '',
                'activity': i.activity or '',
                'activity_type': i.activity_type or '',
                'court_ids': i.court_ids or [],
                'company_id': i.company_id.id or 0,
                'company_name': i.company_id.name or '',
                'icon': binary_url
            })

        return valid_response(part, message='All Games have been fetched successfully', is_http=True)

    @http_exception_handler
    @http.route(ROUTE_BASE + 'get_court', type="http", auth="user", methods=["GET"], csrf=False)
    def get_court(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)

        """returns list of Court"""
        activity_id = payload.get('activity_id', False)
        if activity_id:
            courts = request.env['sports.activity'].sudo().browse(int(activity_id)).court_ids
        else:
            courts = request.env['sports.court'].sudo().search([])
        part = []
        for i in courts:
            part.append({
                'id': i.id or 0,
                'sequence': i.sequence or '',
                'name': i.name or '',
                'company_id': i.company_id.id or 0,
                'company_name': i.company_id.name or '',
            })

        return valid_response(part, message='All Courts have been fetched successfully', is_http=True)

    # @http.route(ROUTE_BASE + 'get_available_slots_for_court', type="http", auth="user", methods=["GET"], csrf=False)
    # def get_available_slots_for_court(self, **payload):
    #     court_id = int(payload.get('court_id'))
    #
    #     # booking_date = datetime.strptime(booking_date, DT)
    #
    #     court = request.env['sports.court'].sudo().browse(court_id)
    #     activities = request.env['sports.activity'].sudo().search([('court_ids', 'in', court.id)])
    #     slots = request.env['sports.slot'].search([('sports_id', 'in', activities.ids)]).sorted('from_time')
    #
    #     BookingObj = request.env['member.approval'].sudo()
    #     available_slots = []
    #
    #     for slot in slots:
    #         booking_id = BookingObj.search([
    #             ('state', 'not in', ['cancel', 'expire']),
    #             ('court_id', '=', court_id),
    #             ('slot_id.slot', '=', slot.slot),
    #             ('date_from', '=', str(payload.get('booking_date')))
    #         ])
    #
    #         if not booking_id:
    #             available_slots.append({
    #                 'id': slot.id or 0,
    #                 'sports_id': slot.sports_id.id or 0,
    #                 'sports_name': slot.sports_id.activity or '',
    #                 'remarks': slot.remarks or '',
    #                 'slot': slot.slot,
    #                 'start_time': slot.from_time,
    #                 'end_time': slot.to_time
    #             })
    #
    #     response_data = {
    #         'court_name': court.name,
    #         'available_slots': available_slots,
    #     }
    #
    #     return valid_response(response_data,
    #                           message='Available slots for the specified court have been fetched successfully',
    #                           is_http=True)

    @http.route(ROUTE_BASE + 'get_available_slots_for_court', type="http", auth="user", methods=["GET"], csrf=False)
    def get_available_slots_for_court(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        court_id = int(payload.get('court_id'))
        booking_date = payload.get('booking_date')
        court = request.env['sports.court'].sudo().search([('id', '=', court_id)])
        activities = request.env['sports.activity'].sudo().search([('court_ids', 'in', [court.id])])
        # slots = request.env['sports.slot'].search([('sports_id', 'in', activities.ids)]).sorted('from_time')
        current_time_float = time.time()
        current_time = datetime.datetime.fromtimestamp(current_time_float)
        new_time = current_time + timedelta(hours=4)
        formatted_time = new_time.strftime('%H:%M')
        hours, minutes = map(int, formatted_time.split(':'))
        time_float = hours + minutes / 60.0
        date_booked = datetime.datetime.strptime(booking_date, '%Y-%m-%d').date()
        if date_booked == datetime.datetime.now().date():
            slots = request.env['sports.slot'].search([('sports_id', 'in', activities.ids)]).sorted(
                'from_time').filtered(lambda slot: slot.from_time >= time_float)
        else:
            slots = request.env['sports.slot'].search([('sports_id', 'in', activities.ids)]).sorted('from_time')
        BookingObj = request.env['member.approval'].sudo()
        provided_slot = payload.get('slot')

        if provided_slot:
            booking_id = BookingObj.search([
                ('state', 'not in', ['cancel', 'expire']),
                ('court_id', '=', court_id),
                ('slot_id', '=', int(provided_slot)),
                ('date_from', '>=', booking_date)
            ])
            if booking_id:
                return valid_response({}, message=f"Slot {provided_slot} is already booked.", is_http=True)
            slot = request.env['sports.slot'].search([
                ('sports_id', 'in', activities.ids),
                ('id', '=', int(provided_slot))
            ])
            if not slot:
                return valid_response({}, message=f"Slot {provided_slot} is not available for this court and date.",
                                      is_http=True)
            response_data = {
                'court_name': court.name,
                'available_slots': [{
                    'id': slot.id,
                    'sports_id': slot.sports_id.id,
                    'sports_name': slot.sports_id.activity,
                    'remarks': slot.remarks,
                    'slot': slot.slot,
                    'start_time': slot.from_time,
                    'end_time': slot.to_time
                }]
            }

        else:
            available_slots = []
            for slot in slots:
                date_object = datetime.datetime.strptime(booking_date, '%Y-%m-%d').date()

                is_blocked = request.env['court.blocking'].sudo()._check_availability(date_object, court_id,
                                                                                      slot.id)

                booking_id = BookingObj.search([
                    ('state', 'not in', ['cancel', 'expire']),
                    ('court_id', '=', court_id),
                    ('slot_id.slot', '=', slot.slot),
                    ('date_from', '=', booking_date)
                ])
                if not booking_id and not is_blocked:
                    available_slots.append({
                        'id': slot.id or 0,
                        'sports_id': slot.sports_id.id or 0,
                        'sports_name': slot.sports_id.activity or '',
                        'remarks': slot.remarks or '',
                        'slot': slot.slot,
                        'start_time': slot.from_time,
                        'end_time': slot.to_time
                    })

            response_data = {
                'court_name': court.name,
                'available_slots': available_slots,
            }

        return valid_response(response_data,
                              message='Available slots for the specified court have been fetched successfully',
                              is_http=True)

    @http.route(ROUTE_BASE + 'get_member_details', type="http", auth="user", methods=["GET"], csrf=False)
    def get_member_details(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        member_id = payload.get('member_id', False)
        if member_id:
            member = request.env['res.partner'].sudo().browse(int(member_id))
            user_id = payload.get('user_id', False)
            user = request.env['res.users'].sudo().browse(int(user_id))
        else:
            user_id = payload.get('user_id', False)
            user = request.env['res.users'].sudo().browse(int(user_id))
            member = request.env['res.partner'].sudo().browse(user.partner_id.id)

        dependent_list = []
        if member.child_ids:
            for i in member.child_ids:
                if i.free_member:
                    dependent_list.append({
                        'name': i.name,
                        'dependent_type': i.dependent_type,
                        'age': i.age
                    })
        part = []
        for i in member:
            part.append({
                'name': i.name or '',
                'surname': i.surname or '',
                'membership_no': i.membership_no or '',
                'dependant_type': i.dependent_type or '',
                'company_name': i.company_id.name or '',
                'address': i.contact_address or '',
                'member_category_id': i.membership_type_id.id,
                'member_category': i.membership_type_id.name,
                'email': i.email,
                'gender': i.gender,
                'phone': i.phone,
                'dependent_list': dependent_list,
                'age': i.age,
                'whatsapp_no': i.whatsapp_no,
                'membership_validity': i.membership_validity,
                'image': i.image_1920.decode('utf-8') if i.image_1920 else False,
            })

        return valid_response(part, message='Member Details have been fetched successfully', is_http=True)

    @http.route(ROUTE_BASE + 'get_history', type="http", auth="user", methods=["GET"], csrf=False)
    def get_history(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        member_id = payload.get('member_id', False)
        user_id = payload.get('user_id', False)
        user = request.env['res.users'].sudo().browse(int(user_id))
        booking_date = payload.get('date', False)
        if booking_date and member_id:
            booking_details = request.env['member.approval'].sudo().search(
                [('member_id', '=', int(member_id)),
                 ('date_from', '=', str(booking_date))], order='booking_date desc')
        else:
            booking_details = request.env['member.approval'].sudo().search(
                [('member_id', '=', int(user.partner_id.id))], order='booking_date desc')
        part = []
        for i in booking_details:

            sale_orders = request.env['sale.order'].sudo().search([
                ('booking_id', '=', i.id),  # Check for sale orders related to this booking_id
                ('state', '!=', 'cancel')  # Only check confirmed or completed sale orders
            ])

            booking_inv = sale_orders.mapped('invoice_ids')
            booking_pays = sale_orders.mapped('payment_id')


            is_pay = False
            sale_without_payment = sale_orders.filtered(lambda order: not order.invoice_ids and order.state != 'cancel')

            if any(inv.payment_state not in ['paid', 'in_payment'] and inv.state != 'cancel' for inv in booking_inv):
                is_pay = True
            elif sale_without_payment:
                is_pay = True

            part.append({
                'name': i.name,
                'booking_id': i.id,
                'member_id': i.member_id.id,
                'member_name': i.member_id.name,
                'activity': i.sports_activity.activity,
                'activity_id': i.sports_activity.id,
                'court_id': i.court_id.id,
                'court_name': i.court_id.name,
                'gender': i.gender,
                'starting date': i.date_from,
                'slot_id': i.slot_id.id,
                'slot_name': i.slot_id.display_name,
                'membership_no': i.membership_no,
                'booking_date': i.booking_date,
                'no_guest': i.no_guests,
                'state': i.state,
                'state_name': dict(i._fields['state']._description_selection(request.env))[
                                  i.state] or '',
                'is_pay':is_pay,
            })

        return valid_response(part, message='Booking Details have been fetched successfully', is_http=True)

    @http.route(ROUTE_BASE + 'get_available_slots_for_activity', type="http", auth="user", methods=["GET"], csrf=False)
    def get_available_slots_for_activity(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)

        activity_id = payload.get('activity_id')
        booking_date_str = payload.get('booking_date')

        if not activity_id or not booking_date_str:
            return valid_response({}, message="Missing activity_id or booking_date", status_code=400, is_http=True)

        activity = request.env['sports.activity'].browse(int(activity_id))

        try:
            booking_date = datetime.strptime(booking_date_str, "%Y-%m-%d").date()
        except ValueError:
            return valid_response({}, message="Invalid booking_date format", status_code=400, is_http=True)

        current_user = request.env.user
        current_partner = current_user.partner_id
        parent_partner = current_partner.parent_id
        child_partners = request.env['res.partner'].sudo().search([('parent_id', '=', current_partner.id)])
        date_time_current = datetime.now()

        result = []

        for court in activity.court_ids:
            all_slots = request.env['sports.slot'].search([
                ('court_id', '=', court.id),
                ('sports_id', '=', activity.id),
            ])

            booked_slots = request.env['member.approval'].sudo().search([
                ('court_id', '=', court.id),
                ('date_from', '=', booking_date),
                ('state', '=', 'approved'),
            ]).mapped('slot_id.id')

            available_slots = []
            for slot in all_slots:
                if slot.id in booked_slots:
                    continue

                # Construct datetime from booking_date and from_time float
                float_value = slot.from_time
                time_delta = timedelta(hours=int(float_value), minutes=int((float_value % 1) * 60))
                slot_time = (datetime(1, 1, 1) + time_delta).time()
                slot_datetime = datetime.combine(booking_date, slot_time)

                # Check previous bookings (self, parent, child)
                prev_bookings = request.env['member.approval'].sudo().search([
                    ('sports_activity', '=', activity.id),
                    ('state', '!=', 'cancel'),
                    ('member_id', '=', current_partner.id),
                ]).filtered(lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)

                prev_bookings_dep = request.env['member.approval'].sudo().search([
                    ('sports_activity', '=', activity.id),
                    ('state', '!=', 'cancel'),
                    ('member_id', '=', parent_partner.id),
                ]).filtered(lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)

                prev_bookings_child = request.env['member.approval'].sudo().search([
                    ('sports_activity', '=', activity.id),
                    ('state', '!=', 'cancel'),
                    ('member_id', 'in', child_partners.ids),
                ]).filtered(lambda x: (x.datetime_to + timedelta(hours=4)) > date_time_current)

                # Check if slot is blocked
                is_blocked = request.env['court.blocking'].sudo()._check_availability(booking_date, court.id, slot.id)

                # Final check
                if date_time_current > slot_datetime:
                    continue
                if prev_bookings or prev_bookings_dep or prev_bookings_child:
                    continue
                if is_blocked:
                    continue

                # Append if all checks passed
                available_slots.append(slot)

            # Sort by from_time
            sorted_slots = sorted(available_slots, key=lambda s: s.from_time)

            result.append({
                'court_id': court.id,
                'court_name': court.name,
                'available_slots': [
                    {
                        'slot_id': slot.id,
                        'slot_name': slot.slot,
                        'from_time': slot.from_time,
                        'to_time': slot.to_time
                    }
                    for slot in sorted_slots
                ]
            })

        return valid_response(result, message="Available slots fetched successfully", status_code=200, is_http=True)


    @http.route(ROUTE_BASE + 'get_banner_images', type="http", auth="user", methods=["GET"], csrf=False)
    def get_banner_images(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        user_id = payload.get('user_id', False)
        user = request.env['res.users'].sudo().browse(int(user_id))
        banner_images = [{
            'banner_image_url_1': user.company_id.banner_image_url1 if user.company_id.banner_image_url1 else '',
            'banner_image_1': user.company_id.banner_image1 if user.company_id.banner_image1 else '',
            'title_1': user.company_id.title_1 if user.company_id.title_1 else '',
            'desc_1': user.company_id.desc_1 if user.company_id.desc_1 else '',
            'date_1': user.company_id.date_1 if user.company_id.date_1 else '',
            'banner_image_url_2': user.company_id.banner_image_url2 if user.company_id.banner_image_url2 else '',
            'banner_image_2': user.company_id.banner_image2 if user.company_id.banner_image2 else '',
            'title_2': user.company_id.title_2 if user.company_id.title_2 else '',
            'desc_2': user.company_id.desc_2 if user.company_id.desc_2 else '',
            'date_2': user.company_id.date_2 if user.company_id.date_2 else '',
            'banner_image_url_3': user.company_id.banner_image_url3 if user.company_id.banner_image_url3 else '',
            'banner_image_3': user.company_id.banner_image3 if user.company_id.banner_image3 else '',
            'title_3': user.company_id.title_3 if user.company_id.title_3 else '',
            'desc_3': user.company_id.desc_3 if user.company_id.desc_3 else '',
            'date_3': user.company_id.date_3 if user.company_id.date_3 else '',
            'banner_image_url_4': user.company_id.banner_image_url4 if user.company_id.banner_image_url4 else '',
            'banner_image_4': user.company_id.banner_image4 if user.company_id.banner_image4 else '',
            'title_4': user.company_id.title_4 if user.company_id.title_4 else '',
            'desc_4': user.company_id.desc_4 if user.company_id.desc_4 else '',
            'date_4': user.company_id.date_4 if user.company_id.date_4 else '',

        }]

        return valid_response(banner_images, message='Banner Image Details have been fetched successfully',
                              is_http=True)

    @http.route(ROUTE_BASE + 'get_notifications', type="http", auth="user", methods=["GET"], csrf=False)
    def get_notifications(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        print(payload.get('member_id'))
        member = payload.get('member_id')

        notifications = request.env['kg.notification'].sudo().search([('state', '=', 'un_read'),('member_id','=',int(member))])

        data = []
        for rec in notifications:
            data.append({
                'id': rec.id,
                'name': rec.name,
                'type': rec.type,
                'description': rec.description,
                'state': rec.state,
            })
        return (valid_response(data, message="Unread notifications fetched successfully", status_code=200, is_http=True))

    @http.route(ROUTE_BASE + 'notification_count', type="http", auth="user", methods=["GET"], csrf=False)
    def notification_count(self, **payload):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401, is_http=True)
        member = payload.get('member_id')
        notifications = request.env['kg.notification'].sudo().search_count([('state', '=', 'un_read'),('member_id','=',int(member))])
        data = []
        if notifications:
            data.append({
                'count':notifications
            })
        return valid_response(data, message="Unread notifications fetched successfully", status_code=200, is_http=True)

    # @http.route(ROUTE_BASE + 'get_payment_link', type="http", auth="user", methods=["GET"], csrf=False)
    # def get_payment_link(self, **payload):
    #     session_check = self.session_check()
    #     if session_check:
    #         return valid_response({}, message='Session expired', status_code=401, is_http=True)
    #
    #     booking_id = payload.get('member_id')



    def session_check(self):
        session_id = request.httprequest.cookies.get('session_id')
        user_id = request.env.user
        if not user_id:
            return True
        else:
            status = user_id.session_ids.mapped('status')
            line = user_id.session_ids.filtered(lambda x: x.status == 'active')
            if line.session_id == session_id:
                return True
            else:
                line.status = 'expired'
