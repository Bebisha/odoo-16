from odoo import fields, models, api

class ServiceTypes(models.Model):
    _name = "service.types"
    _description = "Travel management Service types"

    name = fields.Char(string='Title',required=True)
    expiration_period = fields.Integer(string='Expiration Period')


