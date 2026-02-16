import datetime
import functools
import json
import logging
import pytz
from datetime import time
from datetime import date
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DT
from odoo import http, _, fields
from odoo.addons.kg_mobile_api.common import (valid_response, invalid_response, ROUTE_BASE, get_user)
from odoo.addons.payment.controllers.post_processing import PaymentPostProcessing
from odoo.addons.payment.controllers.portal import PaymentPortal



from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.exceptions import UserError
from odoo.http import request
from datetime import date, datetime, timedelta
from odoo.api import Environment
from odoo import http
from odoo import SUPERUSER_ID
from odoo import registry as registry_get
from odoo.fields import Command


_logger = logging.getLogger(__name__)


class GetDBName():
    def getdbname(self):
        return 'INDIACLUB'


def json_exception_handler(func):
    """Calls the given function by by-passing the error and convert it to a
        json/http response type(dedicated to only json type requests.)"""

    @functools.wraps(func)
    def wrap(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except (AccessError, MissingError) as e:
            return invalid_response('Access/Missing Error', e, 503, False)
        except (UserWarning, UserError) as e:
            return invalid_response('User Error/Warning', e, 503, False)
        # except Exception as e:
        #     if 'is not present in table' in str(e):
        #         return invalid_response('Invalid Argument',
        #                                 'One of the passed values(database ID) does not exist or has been deleted in the server.', 503,
        #                                 False)
        #     return invalid_response('Unknown Exception', e, 503, False)

    return wrap


def validate_json_token(func):
    @functools.wraps(func)
    def wrap(self, *args, **kwargs):
        """."""
        access_token = request.httprequest.headers.get("session_token")
        # data = json.loads(request.httprequest.data)
        # access_token = data.get("session_token")
        if not access_token:
            return invalid_response("Token Not Found",
                                    "missing access token(session_token) in request header", 401, is_http=False)
        access_token_payload = (
            request.env["api.access_token"].sudo().search([("token", "=", access_token)], order="id DESC", limit=1)
        )

        if access_token_payload.find_one_or_create_token(user_id=access_token_payload.user_id.id) != access_token:
            return invalid_response("Token Expired", "token seems to have expired or invalid", 401, is_http=True)

        request.session.uid = access_token_payload.user_id.id
        request.uid = access_token_payload.user_id.id
        return func(self, *args, **kwargs)

    return wrap


class IndiaCLubAPIPost(http.Controller):
    """
    This class includes all end-points need to be interacted with external APIs.
    """

    def _create_attachment(self, file, res_id):
        if not file:
            return False
        Attachment = request.env['ir.attachment'].sudo()
        attachment_id = Attachment.create({
            'name': request.env.user.name,
            'type': 'binary',
            'datas': file.encode(),
            'res_model': 'res.partner',
            'res_id': res_id
        })
        return attachment_id.datas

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

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = request.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)
        return tz.localize(datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_booking', type="json", auth="user", methods=["POST"], csrf=False)
    def create_booking(self, **payload):
        data = json.loads(request.httprequest.data)
        user_id = data.get('user_id', False) or payload.get('user_id', False)
        user_id = get_user(user_id)
        member_id = data.get('member_id', False)
        member = request.env['res.partner'].sudo().browse(int(member_id))


        membership_no = member.membership_no
        email_id = data.get('email_id', False)
        activity_id = data.get('activity', False)
        activity = request.env['sports.activity'].sudo().browse(int(activity_id)).id
        court_id = data.get('court_id', False)
        gender = data.get('gender', False)
        gsm = data.get('gsm', False)
        date_from = data.get('date_from', False)
        date_to = data.get('date_from', False)
        slot_id = data.get('slot_id', False)
        # booking_date = datetime.datetime.now()
        # booking_date = datetime.strptime(data['booking_date'], DT)
        no_of_members = data.get('no_of_members', False)
        no_guests = data.get('no_guests', False)

        if member.membership_validity:
            if member.membership_validity < fields.Date.today():
                warning_message = 'Your membership has expired. Please renew your membership to continue.'
                return valid_response(
                    {},  # or True, depending on your logic
                    message=warning_message,
                    is_http=False
                )

        booking_date = datetime.strptime(data['date_from'], DT)
        booking_dat = datetime.strptime(data['booking_date'], DT)
        datetime_from, datetime_to = self.website_get_datetime(int(slot_id), date_from, date_to)
        dat1 = datetime.strptime(datetime_from, '%Y-%m-%d %H:%M:%S')
        dt_from = self.tz_datetime(dat1.year, dat1.month, dat1.day, dat1.hour, dat1.minute)
        dat2 = datetime.strptime(datetime_to, '%Y-%m-%d %H:%M:%S')
        dt_to = self.tz_datetime(dat2.year, dat2.month, dat2.day, dat2.hour, dat2.minute)
        from_date_new = datetime.strptime(str(dt_from.date()), "%Y-%m-%d")
        to_date_new = datetime.strptime(str(dt_from.date()), "%Y-%m-%d")


        # Check availability conditions
        court_id = int(court_id)
        court = request.env['sports.court'].sudo().browse(court_id)
        slot_id = int(slot_id)
        booking_id = request.env['member.approval'].sudo().search([
            ('state', 'not in', ['cancel', 'expire']),
            ('court_id', '=', court_id),
            ('slot_id', '=', slot_id),
            ('date_from', '>=', booking_date)
        ])
        booking_obj = request.env['member.approval'].search([('member_id', '=', member.id)])
        data = request.env['sale.order'].search([('booking_id', 'in', booking_obj.ids)])
        booking_inv = data.mapped('invoice_ids')
        booking_pays = data.mapped('payment_id')
        sale_without_payment = data.filtered(lambda order: not order.invoice_ids and order.state != 'cancel')
        if any(inv.payment_state not in ['paid', 'in_payment'] and inv.state != 'cancel' for inv in booking_inv):
            values = {
                'outstanding': True,
            }
            return valid_response(values, message=f"Please settle any outstanding fines for canceled bookings before making a new booking!!!", is_http=False)


        elif sale_without_payment:
            values = {
                'outstanding': True,
            }
            return valid_response(values, message=f"Please settle any outstanding fines for canceled bookings before making a new booking!!!", is_http=False)

        if booking_id:
            return valid_response({}, message=f"Slot {slot_id} is already booked.", is_http=False)

        slot = request.env['sports.slot'].search([
            ('id', '=', slot_id),
            ('sports_id.court_ids', 'in', court_id)  # Assuming 'court_ids' is the reverse relation on sports.activity
        ])

        if not slot:
            return valid_response({}, message=f"Slot {slot_id} is not available for this court and date.",
                                  is_http=False)

        slot_datetime_from = datetime.combine(booking_date, time(int(slot.from_time), int((slot.from_time % 1) * 60)))
        slot_datetime_to = datetime.combine(booking_date, time(int(slot.to_time), int((slot.to_time % 1) * 60)))

        datetime_from_obj = datetime.strptime(datetime_from, '%Y-%m-%d %H:%M:%S')
        datetime_to_obj = datetime.strptime(datetime_to, '%Y-%m-%d %H:%M:%S')

        if datetime_from_obj < slot_datetime_from or datetime_to_obj > slot_datetime_to:
            return valid_response({}, message="Slot is not available for the specified date and time.", is_http=False)

        is_blocked = request.env['court.blocking'].sudo()._check_availability(booking_date.date(), court_id, slot_id)
        time_now = datetime.now().time()
        slot_date = datetime.combine(booking_date.date(), dt_from.time())
        prev_bookings = request.env['member.approval'].sudo().search([
            ('sports_activity', '=', int(activity)),
            ('state', 'not in', ['completed', 'cancel']),
            ('member_id', '=', member.id)
        ])
        prev_bookings_dep = request.env['member.approval'].sudo().search([
            ('sports_activity', '=', int(activity)),
            ('state', 'not in', ['completed', 'cancel']),
            ('member_id', '=', member.parent_id.id)
        ])
        partner_id = member.parent_id
        prev_bookings_new = request.env['member.approval'].sudo().search([
            ('sports_activity', '=', int(activity)),
            ('state', 'not in', ['completed', 'cancel']),
            ('member_id', 'in', partner_id.ids)
        ])
        # booking_date = datetime.strptime(data['booking_date'], DT)
        current_datetime = datetime.now()

        # Convert booking_date to a date object for comparison
        booking_date_date = booking_date.date()

        # Check if the booking date is before today
        if booking_date_date < date.today() or (
                booking_date_date == date.today() and slot_datetime_from < (
                current_datetime.now() + timedelta(hours=4))):
            return valid_response({}, message="Booking date and time cannot be in the past.", is_http=False)

        # Check if there is a booking for the same sport that is not completed or canceled
        existing_booking = request.env['member.approval'].sudo().search([
            ('sports_activity', '=', int(activity)),
            ('state', 'not in', ['completed', 'cancel', 'expire']),
            ('member_id', '=', member.id),
            ('id', '!=', booking_id.id)  # Exclude the current booking being created
        ])

        if existing_booking:
            return valid_response({}, message=f"You already have an ongoing booking for this sport.", is_http=False)

        is_out_of_time = prev_bookings or prev_bookings_dep or prev_bookings_new

        if is_blocked:
            return valid_response({}, message='Slot is blocked.', is_http=False)
        elif is_out_of_time:
            return valid_response({}, message='Slot is unavailable due to time constraints.', is_http=False)
        else:
            booking_id = request.env['member.approval'].sudo().create({
                'member_id': member.id,
                'email': email_id,
                'company_id': request.env.user.company_id.id,
                'sports_activity': activity,
                'court_id': int(court_id),
                'gender': gender,
                'gsm': gsm,
                'date_from': date_from,
                'slot_id': int(slot_id),
                'booking_date': booking_dat,
                'membership_no': membership_no,
                'no_members': no_of_members,
                'no_guests': no_guests,
                'datetime_from': dt_from,
                'datetime_to': dt_to,
            })

            booking_id._portal_ensure_token()
            booking_id.update({'date_from': from_date_new.date(),
                               'date_to': to_date_new.date()})
            email_values = {'email_to': request.env.user.login}
            # template_id = request.env.ref('kg_booking_portal.mail_template_court_booking').sudo()
            # template_id.send_mail(booking_id.id, force_send=True, email_values=email_values)
            values = {}
            values.update({'access_token': booking_id.access_token,
                           })
            # booking_id.action_schedule_activity()
            values = {
                'booking_id': booking_id.id,
                'booking_reference': booking_id.name,
                'outstanding': False,
            }
            return valid_response(values, message='Booking is Created successfully !',
                                  is_http=False)



    @json_exception_handler
    @http.route(ROUTE_BASE + 'notification_read', type="json", auth="user", methods=["POST"], csrf=False)
    def notification_read(self, **payload):
        data = json.loads(request.httprequest.data)
        notification_id = data.get('notification_id', False)
        if notification_id:

            notification = request.env['kg.notification'].sudo().browse(int(notification_id))
            notification.state = 'read'
            values = {
                'notification_id': notification.id,
            }
            return valid_response(values, message='Notification Read',
                                  is_http=False)

    @json_exception_handler
    @http.route(ROUTE_BASE + 'create_payment_transaction', type="json", auth="user", methods=["POST"], csrf=False)
    def create_payment_transaction(self, **payload):
        data = json.loads(request.httprequest.data)
        booking_id = data.get('booking_id', False)

        if not booking_id:
            _logger.info("Payment creation failed: No booking ID provided.")
            raise ValidationError("No booking ID provided.")

        booking = request.env['member.approval'].sudo().browse(booking_id)
        if not booking.exists():
            _logger.info(f"Payment creation failed: Booking ID {booking_id} not found.")
            raise ValidationError("Booking not found.")

        sale_orders = request.env['sale.order'].sudo().search([
            ('booking_id', '=', booking_id),
            ('state', '!=', 'cancel'),
            ('invoice_status', '!=', 'invoiced'),
        ], limit=1)

        if not sale_orders:
            _logger.info(f"Payment creation failed: No unpaid, active sale orders linked to booking {booking_id}.")
            raise ValidationError("No unpaid, active sale orders linked to this booking.")

        provider = request.env['payment.provider'].sudo().search([
            ('state', '=', 'enabled'),
            ('name', '=', 'CCAvenue')
        ], limit=1)

        if not provider:
            _logger.info("Payment creation failed: CCAvenue provider not found or disabled.")
            raise ValidationError("CCAvenue payment provider is not configured.")

        reference_prefix = sale_orders.name

        # transaction_done = request.env['payment.transaction'].sudo().search([
        #     ('reference', '=', reference_prefix),
        #     ('state', '=', 'done'),
        # ])
        transaction_done = request.env['payment.transaction'].sudo().search([
            '|',
            ('reference', '=', reference_prefix),
            ('reference', 'ilike', f'{reference_prefix}-%'),
            ('state', '=', 'done'),
        ])
        if transaction_done:
            _logger.info(f"Payment creation aborted: A payment with reference {reference_prefix} is already done.")
            raise UserError('One payment has already been made.')

        # transaction_existing = request.env['payment.transaction'].sudo().search([
        #     ('reference', '=', reference_prefix),
        #     ('state', '!=', 'cancel'),
        # ])


        transaction_existing = request.env['payment.transaction'].sudo().search([
            '|',
            ('reference', '=', reference_prefix),
            ('reference', 'ilike', f'{reference_prefix}-%'),
            ('state', '!=', 'cancel'),
        ])

        if transaction_existing:
            for rec in transaction_existing:
                _logger.info(
                    f"Found existing transaction (ID: {rec.id}, State: {rec.state}) for reference {reference_prefix}.")
                rec.sudo().check_ccavenue_status_check()

                if rec.state == 'done':
                    request.env.cr.commit()
                    _logger.info(f"Payment already completed for transaction {rec.id}.")
                    raise UserError('One payment has already been made.')

                elif rec.state == 'pending':
                    request.env.cr.commit()
                    _logger.info(f"Payment in progress for transaction {rec.id}.")
                    raise UserError('A payment is already being processed. Please wait.')
                elif rec.state == 'cancel':
                    payment_portal = PaymentPortal()
                    tx = payment_portal._create_transaction(
                        payment_option_id=provider.id,
                        reference_prefix=reference_prefix,
                        amount=sum(sale_orders.mapped('amount_total')),
                        currency_id=sale_orders[0].currency_id.id,
                        partner_id=sale_orders[0].partner_id.id,
                        flow='redirect',  # CCAvenue uses redirect flow
                        tokenization_requested=False,
                        landing_route='/court/booking',  # Or your custom success URL
                        is_validation=False,
                        custom_create_values={
                            'sale_order_ids': [Command.set(sale_orders.ids)],
                        }
                    )
                    tx.write({
                        'is_mobile': True
                    })

                    _logger.info(f"New payment transaction created with ID {tx.id} for booking {booking_id}.")

                    values = tx._get_processing_values()
                    tx_values = tx.prepare_tx_values(values)
                    encription = provider.ccavenue_checkout_form_generate_values(tx_values)

                    return {
                        'transaction_id': tx.id,
                        'status': tx.state,
                        'encription': encription,
                        'values': values,
                        '__payment_monitored_tx_ids__': tx.id
                    }

                elif rec.state == 'draft':
                    _logger.info(f"Returning existing draft transaction {rec.id} for reuse.")
                    values = rec._get_processing_values()
                    tx_values = rec.prepare_tx_values(values)
                    encription = provider.ccavenue_checkout_form_generate_values(tx_values)
                    rec.write({
                        'is_mobile':True
                    })

                    return {
                        'transaction_id': rec.id,
                        'status': rec.state,
                        'encription': encription,
                        'values': values,
                        '__payment_monitored_tx_ids__': rec.id
                    }

        # ✅ NEW: Using Odoo's standard _create_transaction() instead of manual create
        _logger.info(f"No valid existing transaction found. Creating new transaction for booking {booking_id}.")

        payment_portal = PaymentPortal()
        print(payment_portal,'-[[[[[[[[[[[[[[[[[[[[')
        tx = payment_portal._create_transaction(
            payment_option_id=provider.id,
            reference_prefix=reference_prefix,
            amount=sum(sale_orders.mapped('amount_total')),
            currency_id=sale_orders[0].currency_id.id,
            partner_id=sale_orders[0].partner_id.id,
            flow='redirect',  # CCAvenue uses redirect flow
            tokenization_requested=False,
            landing_route='/court/booking',  # Or your custom success URL
            is_validation=False,
            custom_create_values={
                'sale_order_ids': [Command.set(sale_orders.ids)],
            }
        )
        print(tx,'ppppppppppppppppppppp')
        tx.write({
            'is_mobile': True
        })

        _logger.info(f"New payment transaction created with ID {tx.id} for booking {booking_id}.")

        values = tx._get_processing_values()
        tx_values = tx.prepare_tx_values(values)
        encription = provider.ccavenue_checkout_form_generate_values(tx_values)

        return {
            'transaction_id': tx.id,
            'status': tx.state,
            'encription': encription,
            'values': values,
            '__payment_monitored_tx_ids__':tx.id
        }




    # @json_exception_handler
    # @http.route(ROUTE_BASE + 'create_booking', type="json", auth="user", methods=["POST"], csrf=False)
    # def create_booking(self, **payload):
    #     """Transfer stock from main location to van location.
    #         Here we just create a picking in draft state.
    #     """
    #     data = json.loads(request.httprequest.data)
    #     user = data.get('user_id', False) or payload.get('user_id', False)
    #     user_id = get_user(user)
    #     member_id = data.get('member_id', False)
    #     member = request.env['res.partner'].sudo().browse(int(member_id))
    #     email_id = data.get('email_id', False)
    #     activity = data.get('activity', False)
    #     court_id = data.get('court_id', False)
    #     gender = data.get('gender', False)
    #     gsm = data.get('gsm', False)
    #     date_from = data.get('date_from', False)
    #     date_to = data.get('date_from', False)
    #     slot_id = data.get('slot_id', False)
    #     # booking_date = datetime.datetime.now()
    #     booking_date = datetime.strptime(data['booking_date'], DT)
    #     membership_no = member.membership_no
    #     no_of_members = data.get('no_of_members', False)
    #     no_guests = data.get('no_guests', False)
    #
    #     datetime_from, datetime_to = self.website_get_datetime(int(slot_id), date_from,
    #                                                            date_to)
    #     dat1 = datetime.strptime(datetime_from, '%Y-%m-%d %H:%M:%S')
    #     dt_from = self.tz_datetime(dat1.year, dat1.month, dat1.day,
    #                                dat1.hour, dat1.minute)
    #     dat2 = datetime.strptime(datetime_to, '%Y-%m-%d %H:%M:%S')
    #     dt_to = self.tz_datetime(dat2.year, dat2.month, dat2.day,
    #                              dat2.hour, dat2.minute)
    #     from_date_new = datetime.strptime(str(dt_from.date()), "%Y-%m-%d")
    #     to_date_new = datetime.strptime(str(dt_from.date()), "%Y-%m-%d")
    #
    #     booking_id = request.env['member.approval'].sudo().create({
    #         'member_id': member.id,
    #         'email': email_id,
    #         'company_id': request.env.user.company_id.id,
    #         'sports_activity': activity,
    #         'court_id': int(court_id),
    #         'gender': gender,
    #         'gsm': gsm,
    #         'date_from': date_from,
    #         'slot_id': int(slot_id),
    #         'booking_date': booking_date,
    #         'membership_no': membership_no,
    #         'no_members': no_of_members,
    #         'no_guests': no_guests,
    #         'datetime_from': dt_from,
    #         'datetime_to': dt_to,
    #     })
    #
    #     booking_id._portal_ensure_token()
    #     booking_id.update({'date_from': from_date_new.date(),
    #                        'date_to': to_date_new.date()})
    #     email_values = {'email_to': request.env.user.login}
    #     template_id = request.env.ref('kg_booking_portal.mail_template_court_booking').sudo()
    #     template_id.send_mail(booking_id.id, force_send=True, email_values=email_values)
    #     values = {}
    #     values.update({'access_token': booking_id.access_token,
    #                    })
    #     booking_id.action_schedule_activity()
    #     values = {
    #         'booking_id': booking_id.id,
    #         'booking_reference': booking_id.name,
    #     }
    #     return valid_response(values, message='Booking is Created successfully !',
    #                           is_http=False)

    @json_exception_handler
    @http.route(ROUTE_BASE + 'booking_cancel', type="json", auth="public", methods=["POST"], csrf=False)
    def booking_cancel(self, **payload):
        data = json.loads(request.httprequest.data)
        user_id = data.get('user_id', False) or payload.get('user_id', False)
        user_id = get_user(user_id)
        member_id = data.get('member_id', False)
        member = request.env['res.partner'].sudo().browse(int(member_id))
        booking_name = data.get('booking_ref', False)
        booking = request.env['member.approval'].sudo().search([('name', '=', booking_name), ('member_id', '=', member.id)])
        if booking:
            booking.action_cancel()

            return valid_response({}, message='Booking Cancelled Successfully',
                                  is_http=False)
        else:
            return valid_response({},
                                  message='Booking not found',
                                  is_http=False)

    @json_exception_handler
    @http.route(ROUTE_BASE + 'reset_password', type="json", auth="public", methods=["POST"], csrf=False)
    def reset_password(self, **payload):
        data = json.loads(request.httprequest.data)
        login = data.get('login', False)
        mail_server = request.env['ir.mail_server'].sudo().search([])
        if login and len(mail_server) >= 1:
            reset = request.env['res.users'].sudo().reset_password(login)

            return valid_response({}, message='Reset Mail Send Successfully',
                                  is_http=False)
        else:
            return valid_response({},
                                  message='Please insert a proper login or there is a error in mail server configuration',
                                  is_http=False)

    @http.route(ROUTE_BASE + 'banner_images', type="json", auth="public", methods=["POST"], csrf=False)
    def maid_attendance_list(self, **args):
        registry = registry_get(GetDBName().getdbname())
        with registry.cursor() as cr:
            env = Environment(cr, SUPERUSER_ID, {})
            company = env['res.company'].sudo().browse(1)
            values = {
                'banner_image_url1': company.banner_image_url1,
                'banner_image_url2': company.banner_image_url2,
                'banner_image_url3': company.banner_image_url3,
                'banner_image_url4': company.banner_image_url4,
            }
            return {'status': 'token_error', 'message': "Banner images fetched successfully !",
                    'banner_urls': values}
