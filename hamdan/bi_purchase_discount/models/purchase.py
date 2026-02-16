# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools.misc import formatLang
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero
from itertools import groupby


class PurchaseOrderDiscount(models.Model):
    _inherit = 'purchase.order'

    discount_type = fields.Selection([('global', 'Global Discount'), ('lines', 'Discount on lines')],
                                     string='Discount Type', default='lines')
    discount_mode = fields.Selection([('fixed', 'Fixed Amount'), ('percent', 'Percentage')],
                                     string='Discount Mode', default='fixed')
    discount_global = fields.Float('Discount %')
    discount_amt_global = fields.Float('Discount Amount', digits=[12,4])
    disc_amt_global = fields.Float('Discount Applied')
    order_untaxed = fields.Float("Order Untaxed", compute='_compute_order_line_total_untaxed')
    description = fields.Char("Description")
    delivery_at = fields.Char('Delivery At')
    attention = fields.Char('Attention')

    @api.depends('order_line.product_qty', 'order_line.price_unit')
    def _compute_order_line_total_untaxed(self):
        amount = 0
        for rec in self.order_line:
            amount += rec.product_qty * rec.price_without_discount
        self.order_untaxed = amount


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    discount = fields.Float('Unit Discount', digits=[12,6])
    discount_type = fields.Selection([('global', 'Global Discount'), ('lines', 'Discount on lines')],
                                     string='Discount Type', default='lines', related='order_id.discount_type')
    discount_mode = fields.Selection([('fixed', 'Fixed Amount'), ('percent', 'Percentage')],
                                     string='Discount Mode', default='fixed')
    price_without_discount = fields.Float('Price', digits='Product Price')
    line_untaxed = fields.Float("line untaxed")
    hide_mode = fields.Boolean('Hide', default=False, compute='compute_hide_mode')
    vendor_spec = fields.Text('Vendor Item Spec', help="Used to update the item spec shared by the vendor")

    @api.constrains('product_qty', 'price_without_discount')
    def _check_is_product_qty_negative(self):
        """Function to check if the qty is a negative value"""
        for rec in self:
            if rec.product_qty < 0:
                raise ValidationError(_('Product quantity has to be a positive value'))
            if rec.price_without_discount < 0:
                raise ValidationError(_('Product price has to be a positive value'))

    @api.onchange('discount', 'discount_mode')
    def onchange_discount(self):
        if self.discount_mode == 'fixed':
            if self.discount > self.price_unit:
                raise ValidationError(_('Discount amount cannot exceed the price of the item!'))
        elif self.discount_mode == 'percent':
            if self.discount > 100:
                raise ValidationError(_('Discount amount cannot exceed the price of the item!'))

    @api.depends('order_id.discount_type')
    def compute_hide_mode(self):
        for rec in self:
            if rec.order_id.discount_type == 'global':
                rec.hide_mode = True
            else:
                rec.hide_mode = False

    @api.depends('product_qty', 'price_unit', 'price_without_discount', 'discount', 'taxes_id',
                 'order_id.discount_type',
                 'order_id.disc_amt_global', 'order_id.discount_global', 'order_id.discount_amt_global',
                 'order_id.discount_mode', 'discount_mode')
    def _compute_amount(self):
        for line in self:
            # if line.product_qty <=0:
            #     continue
            discount = 0
            if line.discount_type == 'lines' and line.price_without_discount:
                if line.discount_mode == 'fixed':
                    discount = line.discount
                elif line.discount_mode == 'percent':
                    discount = (line.discount * line.price_without_discount) / 100
                line.discount = discount
            elif line.discount_type == 'global':
                # Global discount has to be distributed based on the number of qty in each line
                line.discount = 0
                sum_of_qty = sum(line.order_id.order_line.mapped('product_qty'))
                if sum_of_qty > 0:
                    if line.order_id.discount_mode == 'fixed' and line.order_id.discount_amt_global:
                        line.order_id.discount_global = 0
                        # line.discount = line.order_id.discount_amt_global / sum_of_qty
                        total_subtotal = sum(line.order_id.order_line.mapped('price_subtotal'))
                        ratio = line.price_subtotal / total_subtotal
                        total_discount = ratio * line.order_id.discount_amt_global
                        line.discount = total_discount/line.product_qty
                    elif line.order_id.discount_mode == 'percent' and line.order_id.discount_global:
                        line.order_id.discount_amt_global = 0
                        line.discount = ((
                                                 line.order_id.discount_global * line.order_id.order_untaxed) / 100) / sum_of_qty

            else:
                line.discount = discount
            line.price_unit = line.price_without_discount - line.discount
        return super(PurchaseOrderLine, self)._compute_amount()

