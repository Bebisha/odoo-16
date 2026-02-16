# -*- coding: utf-8 -*-
from odoo import fields, models


class MailingListTemplates(models.Model):
    _name = 'mailing.list.templates'
    _description = 'Mailing list templates'

    name = fields.Char(string="Name", help="Name of the mailing list template")
    days_after = fields.Integer(string="Days After",
                                help="Number of days after which the "
                                     "template will be send")
    template_id = fields.Many2one('drip.template', string="Drip Template",
                                  help="The template to be sent")
    mailing_id = fields.Many2one('mailing.list', string="Mailing List",
                                 help="Mailing list")
