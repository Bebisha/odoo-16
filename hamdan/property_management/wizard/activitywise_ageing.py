# -*- coding: utf-8 -*-

from odoo import fields, models


class ActivitywiseAgeing(models.Model):
    _name = 'activity.ageing'
    _description = 'Activitywise Ageing Net Balance'

    date_from = fields.Date('Date', default=fields.Date.today())
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    period_length = fields.Integer('Period Length (Days)', default=30)
    business_partner_id = fields.Many2one('res.partner',string='Business Partner')
    sales_rep_id = fields.Many2one('res.users',string='Sales Rep')

    def print_pdf(self):
        data = {}
        data['form'] = self.read()[0]
        return self.env.ref('property_management.'
                            'activity_age_pdf_report').report_action(
            self, data=None)
