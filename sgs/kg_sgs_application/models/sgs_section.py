# -*- coding: utf-8 -*-
from odoo import fields, models


class SgsSection(models.Model):
    _name = 'sgs.section'
    _description = "Section"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    category_ids = fields.One2many('sgs.product.category',inverse_name='section_id')
    regulation_ids = fields.One2many('sgs.regulation',inverse_name='section_id')
    company_id = fields.Many2one('res.company', string='Company', index=True,
                                 default=lambda self: self.env.company)


class SgsRegulations(models.Model):
    _name = 'sgs.regulation'
    _description = "Regulation"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    category_ids = fields.One2many('sgs.product.category',inverse_name='regulation_id')
    section_id = fields.Many2one('sgs.section', 'section')
    company_id = fields.Many2one('res.company', string='Company', index=True,
                                 default=lambda self: self.env.company)
