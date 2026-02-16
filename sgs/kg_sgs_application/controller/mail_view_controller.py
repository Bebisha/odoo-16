import logging

from odoo.http import request, Controller, route
from odoo import http
from datetime import datetime


class ReadonlyController(http.Controller):

    @http.route('/readonly/application/form', type='http', auth='public', website=True)
    def readonly_form(self, **kwargs):
        application_id = kwargs.get('application_id')

        application = request.env['sgs.application'].sudo().browse(int(application_id))
        public_user = request.env.user.sudo().has_group('base.public_user')


        return request.render('kg_sgs_application.portal_my_form_readonly', {
            'application': application,
            'public_user':public_user,
        })