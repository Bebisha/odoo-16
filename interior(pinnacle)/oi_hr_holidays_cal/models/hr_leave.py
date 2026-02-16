'''
Created on Jan 27, 2019

@author: Zuhair Hammadi
'''
from odoo import models, api,fields
from odoo.addons.resource.models.resource import HOURS_PER_DAY


class HolidaysRequest(models.Model):
    _inherit = "hr.leave"

    # def _get_number_of_days(self, date_from, date_to, employee_id):
    #     res = super(HolidaysRequest, self)._get_number_of_days(date_from, date_to, employee_id)
    #     if self.holiday_status_id.calc_type == 'work':
    #         days = (date_to - date_from).days
    #         return {'days': days, 'hours': HOURS_PER_DAY * days}
    #     # else:
    #     #     days = (date_to - date_from).days + 1
    #     #     self.number_of_days = days
    #     #     return {'days': days, 'hours': HOURS_PER_DAY * days}
    #
    #     return res

    def _get_number_of_days(self, date_from, date_to, employee_id):
        res = super(HolidaysRequest, self)._get_number_of_days(date_from, date_to, employee_id)
        # below if  condition is added to clear a validation error while opening old un approved leaves
        if not date_to < fields.datetime.today():
            if self.holiday_status_id.calc_type == 'calendar':
                days = 0.5 if self.request_unit_half else (date_to - date_from).days + 1
                res['days'] = days
                res['hours'] = days * HOURS_PER_DAY
                self.number_of_days = days
        return res