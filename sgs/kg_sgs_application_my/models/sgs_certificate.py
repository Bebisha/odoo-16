# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta


class SgsCertificate(models.Model):
    _name = 'sgs.certi'
    _description = 'Certificate'
    _inherit = ['mail.thread','mail.activity.mixin']


    name = fields.Char(string="Reference Number",tracking=True)
    certi_number = fields.Char(string="Certificate Number",tracking=True)
    issue_date = fields.Date(string="Issue Date", required=True,tracking=True)
    exp_date = fields.Date(string="Expiry Date", required=True,tracking=True)
    tax_invoice = fields.Char(string="Tax Invoice",tracking=True)
    company_id = fields.Many2one('res.company', string='Company', index=True,
                                 default=lambda self: self.env.company)


    @api.onchange('issue_date')
    def onchange_issue_date(self):
        if self.issue_date:
            self.exp_date = self.issue_date + timedelta(days=365)
