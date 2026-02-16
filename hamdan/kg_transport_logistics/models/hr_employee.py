# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    is_supervisor = fields.Boolean('Supervisor', copy=False)
    is_repairer = fields.Boolean('Repairer', copy=False)
    is_transport = fields.Boolean(string='Transport', related='company_id.transport')
