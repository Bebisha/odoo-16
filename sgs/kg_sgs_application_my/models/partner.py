# -*- coding: utf-8 -*-
from odoo import api, fields, models


class Partner(models.Model):
    _inherit = 'res.partner'

    trade_validity = fields.Date('Trade License Validity')
    trade_validity_no = fields.Char('Trade License Number')


    @api.model
    def create(self, vals):
        rec = super(Partner, self).create(vals)
        if not rec.company_id:
            rec.company_id = rec.env.company.id
        return rec
