# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class Users(models.Model):
    _inherit = 'res.users'

    site_id = fields.Char('Site')
    ivms_driver_id = fields.Char('Driver ID')
    driving_permit_expiration = fields.Date('Permit Expiration Date')


class ResPartners(models.Model):
    _inherit = 'res.partner'

    site_id = fields.Char('Site')
    ivms_driver_id = fields.Char('IVMS Driver ID', help="Driver ID synced from IVMS")
    is_driver = fields.Boolean("Is Driver", default=False, compute="compute_is_driver", store=True)
    company_partner_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    is_transport = fields.Boolean('Transport', related="company_partner_id.transport")
    driving_permit_expiration = fields.Date('Permit Expiration Date', help="Permit Expiration date synced from IVMS",
                                            readonly=True)
    pdo_license = fields.Char(string="PDO License")
    pdo_expiry_date = fields.Date(string="PDO Expiry date")
    rop_license = fields.Char(string="ROP License")
    rop_expiry_date = fields.Date(string="ROP Expiry date")



    @api.depends('ivms_driver_id')
    def compute_is_driver(self):
        for rec in self:
            if rec.ivms_driver_id:
                rec.is_driver = True
            else:
                rec.is_driver = False
