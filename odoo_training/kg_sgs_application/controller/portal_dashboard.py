import base64
import json
import math
import re

from werkzeug import urls

from odoo import http, tools, _, SUPERUSER_ID
from odoo.exceptions import AccessDenied, AccessError, MissingError, UserError, ValidationError
from odoo.http import content_disposition, Controller, request, route
from odoo.tools import consteq
from odoo.addons.portal.controllers import portal



class CustomerPortal(portal.CustomerPortal):

    @route(['/my', '/my/home'], type='http', auth="user", website=True)
    def home(self, **kw):

        completed_count = request.env['sgs.application'].search_count([
            ('state', '=', 'completed'),
            ('user_id', '=', request.env.user.id)
        ])

        # Count of pending applications for the current user
        pending_count = request.env['sgs.application'].search_count([
            ('state', '!=', 'completed'),
            ('user_id', '=', request.env.user.id)
        ])
        applications = request.env['sgs.application'].search([
            ('user_id', '=', request.env.user.id)
        ])
        total_seconds = 0

        for rec in applications:
            elapsed_time = rec.elapsed_time
            if elapsed_time:
                hours, minutes, seconds = map(int, elapsed_time.split(':'))

                total_seconds += hours * 3600 + minutes * 60 + seconds

        total_hours = total_seconds / 3600


        chart_data = {
            'pending_applications': pending_count,
            'completed_applications': completed_count,
            'hours_spent': "{:.2f}".format(total_hours),
        }

        values = {
            'chart_data': chart_data,
        }

        return request.render("kg_sgs_application.dashboard_template_name", values)