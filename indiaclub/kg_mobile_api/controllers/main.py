# Part of Odoo. See LICENSE file for full copyright and licensing details.

import json
import logging
import operator

from werkzeug.urls import url_encode

import odoo
import odoo.modules.registry
from odoo import http
from odoo.modules import module
from odoo.exceptions import AccessError, UserError, AccessDenied
# from odoo.http import request
from odoo.http import request, Response, SessionExpiredException
from datetime import datetime, timedelta
import xmlrpc.client

import logging
import werkzeug
from werkzeug.urls import url_encode

from odoo import http, tools, _
from odoo.addons.auth_signup.models.res_users import SignupError
from odoo.addons.web.controllers.home import ensure_db, Home, SIGN_UP_REQUEST_PARAMS, LOGIN_SUCCESSFUL_PARAMS
from odoo.addons.base_setup.controllers.main import BaseSetup
from odoo.exceptions import UserError
from odoo.http import request

_logger = logging.getLogger(__name__)

LOGIN_SUCCESSFUL_PARAMS.add('account_created')


class SessionInherit(http.Controller):

    @http.route('/web/session/authenticate', type='json', auth="none")
    def authenticate(self, db, login, password, base_location=None):
        if not http.db_filter([db]):
            raise AccessError("Database not found.")
        pre_uid = request.session.authenticate(db, login, password)
        user_id = request.env.user.id
        user = request.env['res.users'].sudo().browse(user_id)
        is_portal_user = user.has_group('base.group_portal')
        current_time = datetime.now()
        if is_portal_user:
            timeout = user.allowed_timeout
            active_ids = user.session_ids.filtered(lambda x: x.status == 'active')
            if active_ids:
                for i in active_ids:
                    timeout_time = i.active_date + timedelta(hours=timeout)
                    if current_time > timeout_time:
                        i.update({
                            'status': 'expired',
                            'expiration_date': datetime.now()
                        })
                    else:
                        return {"message": "You have already a active session",
                                "status": True,
                                "status_code": 200,
                                "user_id": user.id,
                                'uid': user.id,
                                'partner_id': user.partner_id.id,
                                }
            else:
                if not http.db_filter([db]):
                    raise AccessError("Database not found.")
                # pre_uid = request.session.authenticate(db, login, password)
                if pre_uid != request.session.uid:
                    # Crapy workaround for unupdatable Odoo Mobile App iOS (Thanks Apple :@) and Android
                    # Correct behavior should be to raise AccessError("Renewing an expired session for user that has multi-factor-authentication is not supported. Please use /web/login instead.")
                    return {'uid': None}
                # Get the session ID
                session_id = request.httprequest.cookies.get('session_id')
                # session_id = request.session.session_id
                user.write({
                    'session_ids': [
                        (0, 0, {
                            'token_id': pre_uid,
                            'session_id': session_id,
                            'active_date': datetime.now(),
                            'status': "active"
                        })]
                })
                request.session.db = db
                registry = odoo.modules.registry.Registry(db)
                with registry.cursor() as cr:
                    env = odoo.api.Environment(cr, request.session.uid, request.session.context)
                    return env['ir.http'].session_info()
        else:
            if not http.db_filter([db]):
                raise AccessError("Database not found.")
            pre_uid = request.session.authenticate(db, login, password)
            if pre_uid != request.session.uid:
                # Crapy workaround for unupdatable Odoo Mobile App iOS (Thanks Apple :@) and Android
                # Correct behavior should be to raise AccessError("Renewing an expired session for user that has multi-factor-authentication is not supported. Please use /web/login instead.")
                return {'uid': None}
            request.session.db = db
            registry = odoo.modules.registry.Registry(db)
            with registry.cursor() as cr:
                env = odoo.api.Environment(cr, request.session.uid, request.session.context)
                return env['ir.http'].session_info()

    @http.route('/web/session/destroy', type='json', auth="user")
    def destroy(self):
        user = request.env.user
        for i in user.session_ids:
            if not i.expiration_date or i.status == 'active':
                i.expiration_date = datetime.now()
                i.status = 'expired'
        request.session.logout()

    @http.route("/session/logout", methods=["POST"], type="json", auth="user", csrf=False)
    def delete(self, **post):
        """Deletes a given token"""
        user = request.env.user
        data = json.loads(request.httprequest.data)
        token_str = data.get("access_token")
        for i in user.session_ids:
            if not i.expiration_date or i.status == 'active':
                i.expiration_date = datetime.now()
                i.status = 'expired'
        return {
            "message": "Logout successful",
            "status": True,
            "status_code": 200,
            "user_id": user.id,
        }
