from odoo import models, fields, api


class VendorRegistrationPortal(models.Model):
    _name = 'vendor.registration.portal'
    _description = 'Vendor Registration Portal'

    name = fields.Char()
