import pytz

from odoo import http
from odoo.http import request
import datetime


class TrainingRequestPortal(http.Controller):
    @http.route(['/training_request_form'], type='http', auth="public", website=True, sitemap=True)
    def training_request_portal(self, **post):
        course_id = request.env['kg.training.courses'].sudo().search([])
        trainer_id = request.env['kg.trainer'].sudo().search([])
        fees_id = request.env['kg.training.fees'].sudo().search([])
        training_type_id = request.env['kg.training.type'].sudo().search([])

        slot_id = request.env['kg.training.slots'].sudo().search([])

        values = {
            'course_id': course_id,
            'trainer_id': trainer_id,
            'fees_id': fees_id,
            'training_type_id': training_type_id,
            'slot_id': slot_id,
        }

        return request.render("kg_indiaclub_training_portal.kg_training_request_form_portal", values)

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = request.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)
        return tz.localize(datetime.datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @http.route(['/training_request_form/submit'], type='http', csrf=False, auth="public", website=True,
                method=['POST', 'GET'])
    def training_request_portal_submit(self, **post):
        get_start_datetime = datetime.datetime.strptime(post.get('start_date_time'), '%d/%m/%Y %H:%M')
        get_end_datetime = datetime.datetime.strptime(post.get('end_date_time'), '%d/%m/%Y %H:%M')

        slot_start_datetime = self.tz_datetime(get_start_datetime.year, get_start_datetime.month,
                                               get_start_datetime.day,
                                               get_start_datetime.hour, get_start_datetime.minute)
        slot_end_datetime = self.tz_datetime(get_end_datetime.year, get_end_datetime.month, get_end_datetime.day,
                                             get_end_datetime.hour, get_end_datetime.minute)


        data = {
            'first_name': post.get('first_name'),
            'last_name': post.get('last_name'),
            'course': post.get('course'),
            'booking_date': post.get('booking_date'),
            'trainer_name': post.get('trainer'),
            'slot': post.get('slots'),
            'start_date': post.get('start_date'),
            'start_datetime': slot_start_datetime,
            'to_datetime': slot_end_datetime,
            'end_date': post.get('end_date'),
            'fee_type': post.get('fees'),
            'training_type': post.get('training_type'),
            'total_fee': post.get('total_amount'),
        }

        training_request_id = request.env['kg.training.request.form'].sudo().create(data)

        return request.render("kg_indiaclub_training_portal.training_request_submit_form",
                              {'ref_id': training_request_id.name})
