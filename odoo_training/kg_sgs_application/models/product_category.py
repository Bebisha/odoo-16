# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ProductCategory(models.Model):
    _name = 'sgs.product.category'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Product Category"

    name = fields.Char(string='Name')
    section_id = fields.Many2one('sgs.section', 'section')
    sub_category_ids = fields.One2many('sgs.sub.category', inverse_name='category_id')


class ProductSubCategory(models.Model):
    _name = 'sgs.sub.category'
    _description = "Product Sub Category"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name')
    category_id = fields.Many2one('sgs.product.category', 'Product Category')
    product_ids = fields.One2many('sgs.product', inverse_name='sub_category_id')
