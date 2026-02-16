# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class SgsCommunication(models.Model):
    _name = 'sgs.communication'
    _description = 'Communication'
    _inherit = ['mail.thread','mail.activity.mixin']
    _rec_name = 'sent_to'

    subject = fields.Char(string="Subject", required=True,tracking=True)
    sent_to = fields.Many2one('res.partner', string="Send To", required=True,tracking=True)
    sec_email_ids = fields.Many2many('res.partner',string="Secondary Email", required=True,tracking=True)
    attachment = fields.Many2many('ir.attachment', relation='communication_rel', string="Attachments",tracking=True)
    content = fields.Html(string='Content',
                          help="Paste the image here.", required=True,tracking=True)
