# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def get_product_landed_cost(self, product_id, move_id):
        for rec in self:
            land_cost = self.env['stock.landed.cost'].search([('picking_ids', '=', rec.id)])
            additional_landed_cost = 0
            for valuation in land_cost.valuation_adjustment_lines:
                if (valuation.product_id.id == product_id) and (
                        valuation.move_id.picking_id.id == self.id) and (valuation.move_id.id == move_id):
                    additional_landed_cost += valuation.additional_landed_cost
            return additional_landed_cost

    def landed_cost_table(self, id):
        landed_dict = {}
        land_cost = self.env['stock.landed.cost'].search([('picking_ids', '=', id)])
        for landed in land_cost.cost_lines:
            product_id = landed.product_id.name
            price_unit = landed.price_unit

            if product_id not in landed_dict:
                landed_dict[product_id] = price_unit
            else:
                landed_dict[product_id] += price_unit

        landed_list = [{'product_id': product_id, 'price_unit': price} for product_id, price in landed_dict.items()]
        return landed_list

    def get_conversion_rate(self, currency):
        # return currency.rate
        return currency._convert(1, self.purchase_id.company_id.currency_id,
                                 self.purchase_id.company_id,
                                 fields.Date.today())

    def get_product_valuation(self, product_id):
        stock_valuation = self.env['stock.valuation.layer'].search(
            [('company_id', '=', self.company_id.id), ('stock_move_id.picking_id', '=', self.id)])
        value = rate = 0
        valuation_dict = []
        for valuation in stock_valuation:
            if valuation.product_id.id == product_id:
                value += valuation.value
                rate += valuation.unit_cost
        valuation_dict = [{'rate': rate, 'value': value}]

        return valuation_dict


class StockMove(models.Model):
    _inherit = 'stock.move'

    base_uom_qty = fields.Float(string='Base UOM Value', compute="_compute_base_uom_qty")
    uom_ref = fields.Many2one('uom.uom', string="Uom Ref", compute="_compute_base_uom_qty")

    @api.depends('product_uom', 'product_uom_qty')
    def _compute_base_uom_qty(self):
        for rec in self:
            if rec.product_id.uom_id.uom_type:
                uom_ref = self.env['uom.uom'].sudo().search([('category_id', '=', rec.product_id.uom_id.category_id.id)]).filtered(lambda y: y.uom_type == 'reference')
                rec.uom_ref = uom_ref if uom_ref else False
                rec.base_uom_qty = rec.product_uom._compute_quantity(rec.product_uom_qty, uom_ref)
            else:
                rec.base_uom_qty = 1
                rec.uom_ref = False


