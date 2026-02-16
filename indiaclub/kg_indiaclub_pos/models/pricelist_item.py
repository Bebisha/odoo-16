# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools, _


class ProductPricelistItems(models.Model):
    _inherit = "product.pricelist.item"

    pos_category_id = fields.Many2one('pos.category', 'Category')

    @api.onchange('product_tmpl_id')
    def _default_pos_category(self):
        for rec in self:
            if rec.product_tmpl_id:
                rec.pos_category_id = rec.product_tmpl_id.pos_categ_id.id

    @api.onchange('pos_category_id')
    def onchange_pos_category(self):
        for rec in self:
            if rec.product_tmpl_id:
                rec.product_tmpl_id.pos_categ_id = rec.pos_category_id.id
                rec.product_tmpl_id.available_in_pos = True
