# -*- coding: utf-8 -*-

from odoo import fields, models


class StockLocation(models.Model):
    _inherit = 'stock.location'

    is_property = fields.Boolean(default=False)

