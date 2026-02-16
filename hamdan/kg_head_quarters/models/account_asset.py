# -*- coding: utf-8 -*-
from datetime import date

from odoo import fields, models, api, _


class AccountAsset(models.Model):
    _inherit = "account.asset"

    related_product_id = fields.Many2one('product.product', required=False)
