# -*- coding: utf-8 -*-
from odoo import api, fields, models


class CRMLead(models.Model):
    _inherit = 'crm.lead'

    custom_crm_create_date = fields.Integer(string='Created on Days', compute='_compute_crm_custom_create_date')
    custom_crm_create_date_int = fields.Integer(string='Created on Days')


    def _compute_crm_custom_create_date(self):
        for record in self:
            if record.create_date:
                today = fields.Date.today()
                create_date = fields.Date.to_date(record.create_date)
                record.custom_crm_create_date = (today - create_date).days
                record.custom_crm_create_date_int = (today - create_date).days
            else:
                record.custom_crm_create_date = 0
                record.custom_crm_create_date_int = 0
