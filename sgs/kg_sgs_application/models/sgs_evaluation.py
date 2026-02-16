# -*- coding: utf-8 -*-
from odoo import models, fields


class SgsCertificate(models.Model):
    _name = 'sgs.evaluation'
    _description='Evaluation Checklist Template'
    _inherit = ['mail.thread','mail.activity.mixin']

    name = fields.Char(string="Name",tracking=True, required=True)
    description = fields.Html(string="Description",tracking=True,required=True)
    company_id = fields.Many2one('res.company', string='Company', index=True,
                                 default=lambda self: self.env.company)
