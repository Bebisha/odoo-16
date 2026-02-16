# -*- coding: utf-8 -*-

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
from odoo.addons.kg_odoo_turnstyles.common import (valid_response, invalid_response, ROUTE_BASE, get_user,
                                              _convert_image_to_base64)
from odoo.exceptions import UserError, MissingError, AccessError
from odoo.http import request
from odoo.tools import float_round, float_is_zero
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DT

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

class KgIndiaClubApiGet(http.Controller):

    @http_exception_handler
    @http.route(ROUTE_BASE + 'get_card_details', type="json", auth="user", csrf=False)
    def get_card_details(self, **post):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401)

        card_number = post.get('card_number')
        login = post.get('login')
        session_id = post.get('session_id')
        session = request.httprequest.cookies.get('session_id')

        if not session_id:
            return valid_response({}, message='Please pass session id', status_code=401)

        if not card_number:
            return valid_response({}, message='Please pass card number', status_code=401)

        if session_id != session:
            return valid_response({}, message='Please pass valid session id', status_code=401)

        member = request.env['res.partner'].sudo().search([('card_number', '=', card_number)])
        part = []
        for i in member:
            part.append({
                'id': i.id,
                'name': i.name or '',
                'membership_no': i.membership_no or '',
                'card_number': i.card_number or '',
                'date_joined':i.date_join.strftime('%d-%m-%Y') or '',
                'membership_card_validity':i.membership_card_validity.strftime('%d-%m-%Y') or '',
                'status': dict(i._fields['status'].selection).get(i.status, ''),
            })

        return valid_response(part, message='Member details fetched successfully')

        # else:
        #     return valid_response({}, message='Please enter Login and Password', status_code=401, is_http=True)

    @http_exception_handler
    @http.route(ROUTE_BASE + 'get_members_details', type="json", auth="user", csrf=False)
    def get_members_details(self, **post):
        session_check = self.session_check()
        if session_check:
            return valid_response({}, message='Session expired', status_code=401)

        """returns all member details"""

        login = post.get('login')
        session_id = post.get('session_id')
        session = request.httprequest.cookies.get('session_id')
        modified_date = post.get('modified_date')
        modified_datetime = ''
        if modified_date:
            modified_datetime = modified_date + " 00:00:00"

        if not session_id:
            return valid_response({}, message='Please pass session id', status_code=401)

        if session_id != session:
            return valid_response({}, message='Please pass valid session id', status_code=401)

        if session_id:
            if modified_datetime:
                member = request.env['res.partner'].sudo().search(
                    [('free_member', '=', True), ('active', 'in', [True, False]),('status_update_date', '>', modified_datetime)]
                )
            else:
                member = request.env['res.partner'].sudo().search(
                    [('free_member', '=', True), ('active', 'in', [True, False])]
                )
            count = len(member)
            part = [{'count': count}]
            for i in member:
                part.append({
                    'name': i.name or '',
                    'membership_no': i.membership_no or '',
                    'card_number': i.card_number or '',
                    'status': dict(i._fields['status'].selection).get(i.status, ''),
                    'date_joined': i.date_join.strftime('%d-%m-%Y') if i.date_join else '',
                    'membership_card_validity': i.membership_card_validity.strftime('%d-%m-%Y') if i.membership_card_validity else '',
                    'created_date': i.create_date.strftime('%d-%m-%Y %H:%M:%S') if i.create_date else '',
                    'modified_date': i.status_update_date.strftime('%d-%m-%Y %H:%M:%S') if i.status_update_date else '',
                })

            return valid_response(part, message='Member details fetched successfully')
        else:
            return valid_response({}, message='Invalid credentials', status_code=401)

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