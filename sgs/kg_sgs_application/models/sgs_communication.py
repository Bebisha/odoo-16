# -*- coding: utf-8 -*-
from odoo import models, fields


class SgsCommunication(models.Model):
    _name = 'sgs.communication'
    _description = 'Communication'
    _inherit = ['mail.thread','mail.activity.mixin']
    _rec_name = 'sent_to'

    subject = fields.Char(string="Subject", required=True,tracking=True)
    sent_to = fields.Many2one('res.partner', string="Send To", tracking=True)
    email_to = fields.Char(string="Send To" ,required=True,)
    sec_email_to = fields.Char(string="Secondary Email",required=True, )
    sec_email_ids = fields.Many2many('res.partner',string="Secondary Email", tracking=True)
    attachment = fields.Many2many('ir.attachment', relation='communication_rel', string="Attachments",tracking=True)
    content = fields.Html(string='Content',
                          help="Paste the image here.", required=True,tracking=True)
    application_id = fields.Many2one('sgs.application')
