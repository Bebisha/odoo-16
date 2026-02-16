# -*- coding: utf-8 -*-

from odoo import models, fields


class MailActivityType(models.Model):
    _inherit = "mail.activity.type"

    category = fields.Selection(selection_add=[('approval', 'Approval')])



class MailActivity(models.Model):

    _inherit = "mail.activity"

    approval_template_line_id = fields.Many2one('approval.template.line', string="Approval Template Line")
