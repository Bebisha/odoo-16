# -*- coding: utf-8 -*-
from odoo import fields, models


class DripTemplate(models.Model):
    _name = 'drip.template'
    _description = 'Drip Template'

    name = fields.Char(string="Subject", help="Subject of the template",
                       required=True)
    mail_body = fields.Html(string='Mail Body',
                            help="Mail body to send to the customer")
    attachment_ids = fields.Many2many('ir.attachment', string='Attachment',
                                      help='Attachments to be sent along with '
                                           'template')
    company_id = fields.Many2one('res.company', string="Company",
                                 help="Current company",
                                 default=lambda self: self.env.company)
