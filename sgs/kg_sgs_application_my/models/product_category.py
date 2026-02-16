# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductCategory(models.Model):
    _name = 'sgs.product.category'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Product Category"

    name = fields.Char(string='Name')
    section_id = fields.Many2one('sgs.section', 'section')
    regulation_id = fields.Many2one('sgs.regulation', 'Regulation')
    sub_category_ids = fields.One2many('sgs.sub.category', inverse_name='category_id')
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)


class ProductSubCategory(models.Model):
    _name = 'sgs.sub.category'
    _description = "Product Sub Category"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    category_id = fields.Many2one('sgs.product.category', 'Product Category')
    product_ids = fields.One2many('sgs.product', inverse_name='sub_category_id')
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)


class ProductStandard(models.Model):
    _name = 'sgs.standard'
    _description = "Standard"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
