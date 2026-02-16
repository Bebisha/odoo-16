from odoo import models, fields


class TravelMedium(models.Model):
    _name = 'travel.medium'

    name = fields.Char(string="Name", required=True)
