# -*- coding: utf-8 -*-
from odoo import fields, models, _, api


class StockQuant(models.Model):
    """ Adding a field in inventory adjustment """
    _inherit = 'stock.quant'

    lpo_ref_no = fields.Char(string='LPO Reference No')
    project_id = fields.Many2one('project.project', string='Project')

    def _get_inventory_move_values(self, qty, location_id, location_dest_id, out=False):
        move_values = super(StockQuant, self)._get_inventory_move_values(qty, location_id, location_dest_id, out)
        updated_move_line_ids = []
        for move_line in move_values['move_line_ids']:
            action, move_id, move_line_dict = move_line
            move_line_dict['project_id'] = self.project_id.id
            updated_move_line_ids.append((action, move_id, move_line_dict))
        move_values['move_line_ids'] = updated_move_line_ids
        return move_values

    @api.model
    def _get_inventory_fields_write(self):
        result = super(StockQuant, self)._get_inventory_fields_write()
        result.extend(('project_id', 'lpo_ref_no'))
        return result


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    project_id = fields.Many2one('project.project', string='Project', readonly=False)
    project_ref = fields.Char(related='picking_id.origin')

class StockChangeProduct(models.TransientModel):
    _inherit = "stock.change.product.qty"

    project_id = fields.Many2one('project.project', string='Project', readonly=False)

    def change_product_qty(self):
        """ Changes the Product Quantity by creating/editing corresponding quant.
        """
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1
        )

        # Before creating a new quant, the quand `create` method will check if
        # it exists already. If it does, it'll edit its `inventory_quantity`
        # instead of create a new one.
        quantity = self.env['stock.quant'].with_context(inventory_mode=True).create({
            'product_id': self.product_id.id,
            'project_id': self.project_id.id,
            'location_id': warehouse.lot_stock_id.id,
            'inventory_quantity': self.new_quantity,
        })._apply_inventory()
        if not quantity:
            quant_id = self.env['stock.quant'].with_context(inventory_mode=True).search(
                [('product_id', '=', self.product_id.id)], limit=1)
            quant_id.write({
                'project_id': self.project_id
            })
        return {'type': 'ir.actions.act_window_close'}

