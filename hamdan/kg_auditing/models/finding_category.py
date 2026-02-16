# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class FindingCategory(models.Model):
    _name = 'finding.category'
    _description = 'Finding Category'

    name = fields.Char(string='Finding Category')