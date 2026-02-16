# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class StockMove(models.Model):
    _inherit = 'stock.move'

    cost = fields.Float("Cost", compute='_compute_cost')
    uom_cost = fields.Float(string="UOM Cost", compute='compute_uom_purchase')

    @api.depends('product_uom', 'uom_cost')
    def compute_uom_purchase(self):
        for rec in self:
            if rec.purchase_line_id:
                purchase_uom = rec.purchase_line_id.product_uom
                purchase_uom_ratio = purchase_uom.ratio
                purchase_uom_type = purchase_uom.uom_type
                purchase_cost = rec.purchase_line_id.price_unit
                receipt_uom = rec.product_uom
                uom_cost = purchase_cost
                if receipt_uom != purchase_uom:
                    uom_cost = purchase_cost / purchase_uom_ratio if purchase_uom_type == 'bigger' else purchase_cost * purchase_uom_ratio
                rec.uom_cost = uom_cost
            else:
                rec.uom_cost = False

    def _compute_cost(self):
        for rec in self:
            transfer = self.env['stock.valuation.layer'].search([('reference', '=', rec.picking_id.name)])
            if transfer:
                for item in transfer:
                    if item.unit_cost:
                        rec.cost = item.unit_cost
                    else:
                        rec.cost = False
            else:
                rec.cost = False


class StockPickingInherits(models.Model):
    _inherit = 'stock.picking'

    is_dunlop = fields.Boolean(string="Is Dunlop", related='company_id.dunlop')
    stock_hold_id = fields.Many2one('stock.holding')
    invoice_ref = fields.Char(string='Invoice Reference')
    invoice_date = fields.Date(string="Invoice Date")
    invoice_attachment = fields.Binary(string='Invoice Attachment')
    landed_cost_count = fields.Integer(compute='_compute_land_cost')
    lc_id = fields.Many2one('letter.of.credit', compute='compute_picking_lc_id')
    landed_cost = fields.Float('Landed Cost', compute="compute_landed_cost_amt")
    supplier_date = fields.Date(string="Supplier Date")
    supplier_reference = fields.Char(string="Supplier Reference")

    def compute_picking_lc_id(self):
        for rec in self:
            if not rec.lc_id and rec.purchase_id:
                rec.lc_id = rec.purchase_id.lc_id.id

    def compute_landed_cost_amt(self):
        """Calculating the landed cost for getting the landed Cost"""
        for rec in self:
            stock_layer = self.env['stock.valuation.adjustment.lines'].search([('move_id.picking_id', '=', rec.id)])
            # if stock_layer:
            rec.landed_cost = sum(stock_layer.mapped('additional_landed_cost'))
            if not stock_layer:
                rec.landed_cost = 0

    def action_view_landed_cost(self):
        self.ensure_one()

        stock_adjustment = self.env['stock.valuation.adjustment.lines'].search(
            [('move_id.picking_id', '=', self.id), ('cost_id.state', '=', 'done')])

        return {
            'type': 'ir.actions.act_window',
            'name': 'Landed Cost',
            'view_mode': 'tree',
            'view_id': self.env.ref('kg_dunlop.stock_valuation_adjustment_tree').id,
            'res_model': 'stock.valuation.adjustment.lines',
            'domain': [('id', 'in', stock_adjustment.ids)],
            'context': "{'group_by': 'product_id'}"
        }

    def _compute_land_cost(self):
        self.ensure_one()
        self.landed_cost_count = False
        stock_adjustment = self.env['stock.valuation.adjustment.lines'].search_count(
            [('move_id.picking_id', '=', self.id)])
        self.landed_cost_count = stock_adjustment

    # @api.depends('origin')
    # def _compute_invoice_ref(self):
    #     self.invoice_ref = False
    #     for rec in self:
    #         invoices = self.env['sale.order'].search([('name', '=', rec.origin)])
    #         rec.invoice_ref = invoices.invoice_ids.ids
