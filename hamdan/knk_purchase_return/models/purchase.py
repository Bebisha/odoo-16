# -*- coding: utf-8 -*-
# Powered by Kanak Infosystems LLP.
# © 2020 Kanak Infosystems LLP. (<https://www.kanakinfosystems.com>).
from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    knk_purchase_return_qty = fields.Float(string="Returned",
                                           compute="_return_qty_count")
    knk_purchase_balanced_qty = fields.Float(string="Balanced")


    def _return_qty_count(self):
        for rec in self:
            picks = rec.env['stock.picking'].search(
                [('id', 'in', rec.order_id.knk_picking_ids.ids),
                 ('state', '=', 'done')])
            qty = 0
            for pick in picks:
                line = pick.move_ids_without_package.filtered(
                    lambda x: x.product_id == rec.product_id)
                qty += line.quantity_done
            rec.knk_purchase_return_qty = qty
            rec.knk_purchase_balanced_qty = (
                rec.qty_received - rec.knk_purchase_return_qty)

    def _prepare_account_move_line(self, move=False):
        result = super(PurchaseOrderLine, self)._prepare_account_move_line()
        if result:
            if self.knk_purchase_return_qty > 0:
                result.update({
                    'quantity': self.knk_purchase_balanced_qty,
                })
        return result


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    out_picking_count = fields.Integer(string="outgoing shipments",
                                       compute="_compute_pick")
    is_shipped = fields.Boolean(compute="_compute_is_shipped")
    knk_picking_ids = fields.Many2many(
        'stock.picking', 'return_picking_rel_purchase',
        string='Returns', copy=False, store=True)
    knk_return_ids = fields.One2many(
        'purchase.order.return', 'knk_purchase_order_id',
        string="Return Orders", readonly=True)



    def action_purchase_return(self):
        for line in self.order_line.filtered(lambda l: l.qty_returned):
            vals = {
                'name': line.product_id.name,
                'product_id': line.product_id.id,
                'product_uom_qty': line.qty_returned,
                'product_uom': line.product_uom.id,
                'location_id': self.picking_type_id.default_location_dest_id.id,
                'location_dest_id': self.picking_type_id.default_location_src_id.id,
                'picking_id': self.picking_ids and self.picking_ids[0].id or False,
                'picking_type_id': self.picking_type_id.id,
                'origin': self.name,
                'company_id': self.company_id.id,
                'procure_method': 'make_to_stock',
                'group_id': self.group_id.id,
                'move_dest_ids': False,
                'state': 'draft',
                'purchase_line_id': line.id,
                'price_unit': line.price_unit,
                'warehouse_id': self.picking_type_id.warehouse_id.id,
                'restrict_partner_id': self.partner_id.id,
            }
            move = self.env['stock.move'].create(vals)
            move._action_confirm()
            move._action_assign()

    @api.depends('knk_picking_ids')
    def _compute_pick(self):
        for rec in self:
            if rec.knk_picking_ids:
                rec.out_picking_count = len(rec.knk_picking_ids.ids)
            else:
                rec.out_picking_count = 0

    def action_view_out_picking(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")
        pickings = self.mapped('knk_picking_ids')
        if len(pickings) > 1:
            action['domain'] = [('id', 'in', pickings.ids)]
        elif pickings:
            form_view = [(self.env.ref('stock.view_picking_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [
                    (state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = pickings.id
        return action

    def purchase_return(self):
        ctxt = self.env.context.copy()
        ctxt.update({
            'default_knk_purchase_order_id': self.id,
        })
        return{
            'name': 'Returns',
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.return',
            'view_mode': 'form',
            'target': 'new',
            'context': ctxt
        }
