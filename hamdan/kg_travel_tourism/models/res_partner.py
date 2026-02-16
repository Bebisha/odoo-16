# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    passport_number = fields.Char(string="Passport Number", help='Passport number')
    is_sheikh = fields.Boolean(string='Sheikh', related="business_group_id.is_sheikh")
    civil_id = fields.Char("Civil Id")

    @api.constrains('is_company')
    def onchange_company_type(self):
        for rec in self:
            if self.env.company.travel_tourism:
                if rec.is_company and not self.env.user.has_group('base.group_system'):
                    raise ValidationError(_("Please contact admin for contact creation"))


class BusinessPartnerGroup(models.Model):
    _inherit = 'business.group'

    is_sheikh = fields.Boolean(string='Sheikh')
