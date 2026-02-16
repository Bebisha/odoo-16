# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import fields, models, _, api


class LetterOfCredit(models.Model):
    _name = 'letter.of.credit'

    name = fields.Char(string='Sequence', copy=False, readonly=True, index=True,
                       default=lambda self: _('New'))

    lc_number = fields.Char('Lc Number', required=True)
    date = fields.Date('Date', default=datetime.today())
    expiry_date = fields.Date("Expiry Date", required=True)

    purchase_ids = fields.One2many('purchase.order', 'lc_id', domain=[('state', '=', 'purchase')],
                                   string="Purchase Orders")
    line_ids = fields.One2many('letter.of.credit.lines', 'lc_id')
    purchase_line_ids = fields.One2many('purchase.order.line', 'lc_id')
    stock_picking_ids = fields.One2many('stock.picking', 'lc_id')
    stock_picking_line_ids = fields.One2many('stock.picking.lines', 'lc_id')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)

    total_lc_amount = fields.Monetary()
    total_amount = fields.Monetary(compute='compute_amount_total')
    total_additional_cost = fields.Monetary(compute='compute_amount_total')

    @api.depends('stock_picking_ids', 'line_ids', 'total_lc_amount')
    def compute_amount_total(self):
        if self.line_ids:
            self.total_additional_cost = sum(self.line_ids.mapped('additional_charges'))
        # if self.stock_picking_ids:
        #     self.total_lc_amount = sum(self.stock_picking_ids.mapped('lc_amt'))

        self.total_amount = self.total_additional_cost + self.total_lc_amount

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'letter.of.credit.sequence') or _('New')
        return super(LetterOfCredit, self).create(vals_list)

    @api.onchange('purchase_ids')
    def onchange_purchase_ids(self):

        for rec in self:
            rec.stock_picking_line_ids = False
            # purchase_line_ids = []  # Create an empty list to store rec.id values
            stock_picking_ids = []  # Create an empty list to store record.id values
            for purchase in rec.purchase_ids:
                picking_id = self.env['stock.picking'].search([('purchase_id', '=', purchase._origin.id)])
                for picking in picking_id:
                    self.write({
                        'stock_picking_line_ids': [(0, 0, {
                            'picking_id': picking.id,
                            'landed_cost': picking.landed_cost
                        })]
                    })
                # for rec in purchase.order_line:
                #     purchase_line_ids.append(rec._origin.id)  # Add rec.id to the list
                # for record in purchase.picking_ids:
                #     #     stock_layer = self.env['stock.valuation.adjustment.lines'].search(
                #     #         [('move_id.picking_id', '=', record._origin.id)])  # Storing the lc amt for correspoding the picking
                #     #     lc_amt = 0
                #     #     if stock_layer:
                #     #         lc_amt = sum(stock_layer.mapped('additional_landed_cost'))
                #     #     record.landed_cost = lc_amt
            #     stock_picking_ids.append((6, 0, purchase.picking_ids.ids))
            # #     stock_picking_ids.extend(purchase.mapped('picking_ids').ids)
            # #
            # #     # Update the stock_picking_ids field with the list of record.id values
            #
            # self.write({
            #     'stock_picking_ids': stock_picking_ids
            # })


class LetterOfCreditLines(models.Model):
    _name = 'letter.of.credit.lines'

    lc_id = fields.Many2one('letter.of.credit')
    product_id = fields.Many2one('product.product', domain=[('detailed_type', '=', 'service')],
                                 required=True)
    additional_charges = fields.Float('Charges')


class StockPickingLine(models.Model):
    _name = "stock.picking.lines"

    lc_id = fields.Many2one('letter.of.credit')
    picking_id = fields.Many2one('stock.picking', 'Name')
    landed_cost = fields.Float('Landed Cost')
