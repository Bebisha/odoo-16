from odoo import models, fields, api, _


class LoadType(models.Model):
    _name = 'load.type'
    _description = 'Load Type'

    name = fields.Char(string="Name")
