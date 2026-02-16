from odoo import models, fields, api, _


class HazardType(models.Model):
    _name = 'hazard.type'
    _description = 'Hazard Type'

    name = fields.Char(string="Name")
    is_required = fields.Boolean(string="Mandatory")
