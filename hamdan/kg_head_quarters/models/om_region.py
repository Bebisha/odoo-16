from odoo import api, fields, models, _


class OMRegion(models.Model):
    _name = 'om.region'
    _description = 'OM Region'

    name = fields.Char(string="Name", required=True)
