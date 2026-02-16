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
        start_date = kw.get('start_date')
        end_date = kw.get('end_date')

        domain = [('user_id', '=', request.env.user.id),('company_id', '=', request.env.user.company_id.id)]
        if start_date:
            domain.append(('create_date', '>=', start_date))
        if end_date:
            domain.append(('create_date', '<=', end_date))

        completed_count = request.env['sgs.application'].search_count(domain + [('state', '=', 'completed')])

        pending_count = request.env['sgs.application'].search_count(domain + [('state', '!=', 'completed')])

        applications = request.env['sgs.application'].search(domain)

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
            'kwargs':kw,
        }

        return request.render("kg_sgs_application.dashboard_template_name", values)
