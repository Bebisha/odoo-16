from odoo import models, fields, api, _


class JourneyLocation(models.Model):
    _name = 'journey.location'
    _description = 'Journey Location'

    name = fields.Char(string="Name")
