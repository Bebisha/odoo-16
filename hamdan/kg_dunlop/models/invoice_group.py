# -*- coding: utf-8 -*-

from odoo import fields, models


class InvoiceGroup(models.Model):
    _name = 'invoice.group'
    _description = ' Invoice Group'

    name = fields.Char(string='Group')
