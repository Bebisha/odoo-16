# -*- coding: utf-8 -*-

from odoo import fields, models


class DocType(models.Model):
    _name = 'doc.type'
    _description = 'Doc Type'
    _rec_name = 'name'

    name = fields.Char(string='Type')
    is_cheque = fields.Boolean(string='Is Cheque', default=False)
    date = fields.Date(string='Date', default=fields.Date.today())
    num = fields.Char(string='Number')
