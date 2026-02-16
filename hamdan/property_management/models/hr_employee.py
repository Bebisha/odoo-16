# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    is_technician = fields.Boolean('Technicians', copy=False)
    is_real_estate = fields.Boolean(string='Real Estate', related='company_id.real_estate')
