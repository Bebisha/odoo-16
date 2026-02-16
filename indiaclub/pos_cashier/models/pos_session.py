# -*- coding: utf-8 -*-
# This module and its content is copyright of Technaureus Info Solutions Pvt. Ltd.
# - © Technaureus Info Solutions Pvt. Ltd 2022. All rights reserved.

from odoo import api, fields, models, _
from odoo.http import request


class PosSession(models.Model):
    _inherit = 'pos.session'

    salesperson_id = fields.Many2one('hr.employee', string="Sales Person")
