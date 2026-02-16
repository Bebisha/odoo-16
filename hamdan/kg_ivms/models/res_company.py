# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ResCompany(models.Model):
    _inherit = 'res.company'

    api_key = fields.Char('API key')
    contractor_no = fields.Char('Contractor no')
    user_name = fields.Char("Username")
    password = fields.Char("Password")
    company_code = fields.Integer('Company Code', groups="base.group_system", tracking=True)
    login_url = fields.Char('Login', groups="base.group_system", tracking=True)
    vehicle_url = fields.Char('Vehicle', groups="base.group_system", tracking=True)
    driver_url = fields.Char('Driver', groups="base.group_system", tracking=True)
    event_update_url = fields.Char('Event Update', groups="base.group_system", tracking=True)
