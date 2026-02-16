# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class SgsSection(models.Model):
    _name = 'sgs.section'
    _description = "Section"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    category_ids = fields.One2many('sgs.product.category',inverse_name='section_id')