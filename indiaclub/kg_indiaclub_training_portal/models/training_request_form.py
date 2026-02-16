# from datetime import datetime
import datetime
import pytz

from odoo import models, fields, api


class KGTrainingFeesInherit(models.Model):
    _inherit = "kg.training.request.form"

    @api.model
    def get_training_amount_values(self, fees):
        if fees:
            fees_id = self.env['kg.training.fees'].sudo().search([('id', '=', fees)])
            return {
                'input_training_type': fees_id.type.id,
                'total_amount': fees_id.amount
            }

    @api.model
    def slot_website_get_datetime(self, slot, dt1, dt2):
        if slot:
            slot_id = self.env['kg.training.slots'].sudo().search([('id', '=', slot)])

            slot_time_from = datetime.timedelta(hours=float(slot_id.from_time))
            slot_1 = str(slot_time_from)
            s1 = dt1 + ' ' + slot_1
            slot_start_format = datetime.datetime.strptime(s1, '%Y-%m-%d %H:%M:%S')
            slot_start_datetime = slot_start_format.strftime('%d/%m/%Y %H:%M')

            slot_time_to = datetime.timedelta(hours=float(slot_id.to_time))
            slot_2 = str(slot_time_to)
            s2 = dt2 + ' ' + slot_2
            slot_end_format = datetime.datetime.strptime(s2, '%Y-%m-%d %H:%M:%S')
            slot_end_datetime = slot_end_format.strftime('%d/%m/%Y %H:%M')

            return {
                'slot_start_datetime': slot_start_datetime,
                'slot_end_datetime': slot_end_datetime
            }
