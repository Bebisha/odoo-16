from odoo import _, api, fields, models


class KgResPartner(models.Model):
    _inherit = 'res.partner'

    fax = fields.Char('Fax')
