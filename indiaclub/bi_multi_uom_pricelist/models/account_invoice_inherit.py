from odoo import models, fields, api, _, Command
from odoo.exceptions import UserError

class AccountMoveInherit(models.Model):
    _inherit = "account.move"

    pricelist_id = fields.Many2one('product.pricelist', string="Pricelist")

    def product_price_update(self):
        for lines in self.invoice_line_ids.filtered(lambda l: l.product_id and l.price_unit > 0.00):
            pricelist_item = self.pricelist_id.item_ids.filtered(
                lambda l: l.compute_price == 'fixed' and l.applied_on == '1_product' and l.uom_id.id == lines.uom_id.id)
            if pricelist_item:
                each_price = self.pricelist_id.item_ids.search(
                    [('product_tmpl_id', '=', lines.product_id.product_tmpl_id.id),
                     ('compute_price', '=', 'fixed'),
                     ('applied_on', '=', '1_product'),
                     ('pricelist_id', '=', self.pricelist_id.id),
                     ('uom_id', '=', lines.uom_id.id)])
                if not each_price:
                    self.pricelist_id.write({'item_ids': [(0, 0, {'applied_on': '1_product',
                                                                  'product_id': lines.product_id.product_tmpl_id.id,
                                                                  'uom_id': lines.uom_id.id,
                                                                  'fixed_price': lines.price_unit})]})
                else:
                    each_price.fixed_price = lines.price_unit

            else:
                self.pricelist_id.write({'item_ids': [(0, 0, {'applied_on': '1_product',
                                                              'product_id': lines.product_id.product_tmpl_id.id,
                                                              'uom_id': lines.uom_id.id,
                                                              'fixed_price': lines.price_unit
                                                              })]})

    @api.onchange('invoice_line_ids')
    def onchange_product(self):
        for line in self.invoice_line_ids:
            if self.pricelist_id and self.partner_id:
                each_price = self.pricelist_id.item_ids.search(
                    [('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                     ('pricelist_id', '=', self.pricelist_id.id), ('uom_id', '=', line.product_id.uom_id.id)])
                if each_price:
                    line.price_unit = each_price[0].fixed_price


    def _stolen_move(self, vals):
        for command in vals.get('line_ids', ()):
            if command[0] == Command.LINK:
                yield self.env['account.move.line'].browse(command[1]).move_id.id
            if command[0] == Command.SET:
                yield from self.env['account.move.line'].browse(command[2]).move_id.ids


    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        if any('state' in vals and vals.get('state') == 'posted' for vals in vals_list):
            raise UserError(_('You cannot create a move already in the posted state. Please create a draft move and post it after.'))
        container = {'records': self}
        with self._check_balanced(container):
            with self._sync_dynamic_lines(container):
                for vals in vals_list:
                    self._sanitize_vals(vals)
                stolen_moves = self.browse(set(move for vals in vals_list for move in self._stolen_move(vals)))
                container['records'] = moves | stolen_moves
            for move, vals in zip(moves, vals_list):
                if 'tax_totals' in vals:
                    move.tax_totals = vals['tax_totals']

        return moves
