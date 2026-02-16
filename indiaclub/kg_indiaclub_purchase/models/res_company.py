from odoo import models, fields, _, api

class ResCompany(models.Model):
    _inherit = 'res.company'

    store_email = fields.Char(string='Store Email')