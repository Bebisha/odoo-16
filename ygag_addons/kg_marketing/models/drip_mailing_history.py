# -*- coding: utf-8 -*-
from odoo import fields, models


class DripMailingHistory(models.Model):
    _name = 'drip.mailing.history'
    _description = 'Drip Mailing History'

    name = fields.Char(string="Name", help="Name of the drip")
    contact_id = fields.Many2one('mailing.contact', string="Contact",
                                 help="Contact of the mailing")
    mailing_id = fields.Many2one('mailing.list', string="Mailing List",
                                 help="Mailing list of mailing")
    template_id = fields.Many2one('drip.template', string="Drip Template",
                                  help="Drip Template of the mailing")
    send_date = fields.Date(string="Send Date", help="Date of the mailing")
    company_id = fields.Many2one('res.company', string="Company",
                                 help="Current company",
                                 default=lambda self: self.env.company)
