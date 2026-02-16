# -*- coding: utf-8 -*-
# Powered by Kanak Infosystems LLP.
# © 2020 Kanak Infosystems LLP. (<https://www.kanakinfosystems.com>).
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime


class PurchaseReturn(models.TransientModel):
    _name = 'purchase.return'
    _description = "Return Order Of Purchase Order"

    @api.model
    def default_get(self, fields_list):
        res = super(PurchaseReturn, self).default_get(fields_list)
        if 'knk_purchase_order_id' in fields_list:
            # res['user_id'] = res['knk_purchase_order_id'].user_id.id
            purchase_order = self.env['purchase.order'].browse(
                res['knk_purchase_order_id'])
            res['user_id'] = purchase_order.user_id.id
            res['company_id'] = purchase_order.company_id.id
        return res

    knk_purchase_order_id = fields.Many2one("purchase.order")
    knk_purchase_return_lines_ids = fields.One2many('purchase.return.line',
                                                    'knk_purchase_return_id',
                                                    string="Product")
    note = fields.Text()
    date_of_return = fields.Datetime(string="Date Of Return",
                                     default=datetime.today(),
                                     required=True)
    user_id = fields.Many2one(
        'res.users', string='Purchase Representative')
    company_id = fields.Many2one(
        'res.company', 'Company',
        required=True,)

    def return_purchase(self):
        return_lines = []
        for lines in self.knk_purchase_return_lines_ids:
            return_line_vals = {
                'knk_product_id': lines.knk_product_id.id,
                'knk_product_qty': lines.knk_product_qty,
                'reason_to_return': lines.reason_to_return
                }
            return_lines.append((0, 0, return_line_vals))
        return_order = {'partner_id': self.knk_purchase_order_id.partner_id.id,
                        'user_id': self.user_id.id,
                        'company_id': self.company_id.id,
                        'date_of_return': self.date_of_return,
                        'knk_purchase_order_id': self.knk_purchase_order_id.id,
                        'knk_purchase_order_return_line_ids': return_lines,
                        'note': self.note}
        return_order_id = self.env['purchase.order.return'].create(return_order)

        return_order_id.button_confirm()


class PurchaseReturnLine(models.TransientModel):
    _name = 'purchase.return.line'
    _description = "Return Order Line From Purchase Order view"
    _rec_name = 'knk_product_id'

    knk_purchase_return_id = fields.Many2one('purchase.return')
    knk_product_id = fields.Many2one('product.product',
                                     string="Product",
                                     required="True",)
    knk_product_qty = fields.Float(string="Quantity")
    move_id = fields.Many2one('stock.move', "Move")
    reason_to_return = fields.Char(string="Reason")

    @api.onchange('knk_purchase_return_id')
    def _domain_change(self):
        domain = []
        for line in self.knk_purchase_return_id.knk_purchase_order_id.order_line:
            if line.qty_received > 0:
                domain.append(line.product_id.id)
        return {
            'domain': {
                'knk_product_id': [('id', 'in', domain)]}
        }

    @api.constrains('knk_product_qty')
    def check_quantity(self):
        for rec in self:
            lines = rec.knk_purchase_return_id.\
                knk_purchase_order_id.order_line.filtered(
                    lambda x: x.product_id == rec.knk_product_id)
            for line in lines:
                if(rec.knk_product_qty > line.knk_purchase_balanced_qty or
                        rec.knk_product_qty > line.product_id.qty_available):
                    raise ValidationError(
                        'Return quantity cannot be more than recieved Quantity')

    @api.constrains('knk_product_qty')
    def check_null_quantity(self):
        for rec in self:
            if rec.knk_product_qty <= 0:
                raise UserError('Return quantity must be atleast 1')
