from datetime import datetime

from odoo import fields, models, tools, _


class CodeEngineReport(models.Model):
    _name = 'code.engine.report'

    brand_id = fields.Many2one('product.product', string="Brand")
    date_added = fields.Date("Added On")
    available = fields.Integer('Available(YGG)')
    sold = fields.Integer('Sold(YGG)')
    expired = fields.Integer('Expired(YGG)')
    uploaded = fields.Integer('Uploaded(YGG)')
    qty_delivered = fields.Integer('Delivered(Odoo)', default=0)
    qty_received = fields.Integer('Received(Odoo)', default=0)
    qty_onhand = fields.Integer(string="Onhand(Odoo)", default=0)

    def load_report_details(self):
        domain_list = []
        reports = self.env['code.engine.report'].search([])
        if reports:
            reports.unlink()
        monitors = self.env['block.code.monitor'].search([])
        out_pick_type = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1)
        in_pick_type = self.env['stock.picking.type'].sudo().search(
            [('code', '=', 'incoming'), ('company_id', '=', self.env.company.id)], limit=1)
        for b in self.env['product.product'].search([]):
            prod_stock_moves = self.env['stock.move'].sudo().search([('company_id', '=', self.env.company.id),
                                                                    ('product_id', '=', b.id),
                                                                    ('picking_id', '!=', False),
                                                                    ('state', '=', 'done')])
            prod_del_stock_moves = prod_stock_moves.filtered(lambda x: x.picking_id.picking_type_id.id == out_pick_type.id)
            prod_rece_stock_moves = prod_stock_moves.filtered(lambda x: x.picking_id.picking_type_id.id == in_pick_type.id)

            b_monitors = monitors.filtered(lambda x: x.brand_id.id == b.id)
            dates_added = b_monitors.mapped('date_added')
            del_pick_dates = prod_del_stock_moves.mapped('date')
            rece_pick_dates = prod_rece_stock_moves.mapped('date')

            all_dates = dates_added + del_pick_dates + rece_pick_dates
            date_only = []
            for d in list(set(all_dates)):
                date_only.append(d.date())

            for d in list(set(date_only)):
                d_monitors = b_monitors.filtered(lambda x: x.date_added.date() == d)
                del_date_moves = prod_del_stock_moves.filtered(lambda x: x.date.date() == d)
                rece_date_moves = prod_rece_stock_moves.filtered(lambda x: x.date.date() == d)
                qty_received = sum(rece_date_moves.mapped('quantity_done'))
                qty_delivered = sum(del_date_moves.mapped('quantity_done'))
                qty_onhand = qty_received - qty_delivered
                record = self.env['code.engine.report'].create({'date_added': d,
                                                                'brand_id': b.id,
                                                                'available': sum(d_monitors.mapped('available')),
                                                                'sold': sum(d_monitors.mapped('sold')),
                                                                'expired': sum(d_monitors.mapped('expired')),
                                                                'uploaded': sum(d_monitors.mapped('uploaded')),
                                                                'qty_onhand': qty_onhand,
                                                                'qty_delivered': qty_delivered,
                                                                'qty_received': qty_received,
                                                                })
                domain_list.append(record.id)
        return {
            'name': _('Inventory Report'),
            'view_type': 'tree',
            'view_mode': 'tree,pivot',
            'domain': [('id', 'in', domain_list)],
            'res_model': 'code.engine.report',
            'type': 'ir.actions.act_window',
            'target': 'current'
        }

    # def load_report_details(self):
    #     domain_list = []
    #     reports = self.env['code.engine.report'].search([])
    #     if reports:
    #         reports.unlink()
    #     monitors = self.env['block.code.monitor'].search([])
    #     out_pick_type = self.env['stock.picking.type'].sudo().search(
    #             [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1)
    #     brands = monitors.mapped('brand_id')
    #     for b in list(set(brands)):
    #         b_monitors = monitors.filtered(lambda x: x.brand_id.id == b.id)
    #         dates_added = b_monitors.mapped('date_added')
    #         for d in list(set(dates_added)):
    #             d_monitors = b_monitors.filtered(lambda x: x.date_added == d)
    #             del_stock_moves = self.env['stock.move'].sudo().search([('company_id', '=', self.env.company.id),
    #                                                                 ('product_id', '=', b.id),
    #                                                                 ('picking_id.picking_type_id', '=', out_pick_type.id),
    #                                                                 ('state', '=', 'done')]).filtered(lambda x: x.date.date() == d)
    #
    #
    #             # stock_moves = self.env['stock.move'].sudo().search([('company_id', '=', self.env.company.id),
    #             #                                                    ('product_id', '=', b.id),
    #             #                                                    ('state', '=', 'done')]).filtered(lambda x: x.date.date() == d)
    #             # del_stock_move = stock_moves.filtered(lambda x: x.sale_line_id)
    #             # rec_stock_move = stock_moves.filtered(lambda x: x.purchase_line_id)
    #
    #             # qty_delivered = 0
    #             # # legacy Order
    #             # legacy_orders = self.env['ygg.legacy.order'].search([('state', 'not in', ['-2', 'pending'])]).filtered(
    #             #     lambda x: x.date_added.date() == d).mapped('order_lines').filtered(
    #             #     lambda x: x.product_id.id == b.id)
    #             # qty_delivered += len(legacy_orders)
    #             #
    #             # # Whitelabel Order
    #             # white_orders = self.env['white.label.order'].search([('state', '=', 'awaiting_fulfillment')]).filtered(
    #             #     lambda x: x.date_created.date() == d).mapped('order_items').filtered(lambda x: x.brand_id.id == b.id)
    #             # qty_delivered += sum(white_orders.mapped('qty'))
    #             #
    #             # # Rewards
    #             # rewards_orders = self.env['ygg.orders.order'].search([('state', '=', 'completed')]).filtered(
    #             #     lambda x: x.created_on.date() == d).mapped('order_lines').filtered(
    #             #     lambda x: x.product_id.id == b.id)
    #             # qty_delivered += sum(rewards_orders.mapped('product_qty'))
    #             #
    #             # # ECOM Orders
    #             # ecom_orders = self.env['ecom.orders'].search([('status', '=', 'completed')]).filtered(
    #             #     lambda x: x.date_placed.date() == d).mapped('line_ids').filtered(lambda x: x.product_id.id == b.id)
    #             # qty_delivered += sum(ecom_orders.mapped('quantity'))
    #             #
    #             # # Group Gift
    #             # group_orders = self.env['group.gift.orders'].search([('status', '=', 'closed')]).filtered(
    #             #     lambda x: x.created_on.date() == d).mapped('order_line').filtered(lambda x: x.brand_id.id == b.id)
    #             # qty_delivered += len(group_orders)
    #
    #             purchase_req = self.env['ygg.purchase.line'].search([('state', '=', 'received'),
    #                                                                  ('request_date', '=', d),
    #                                                                  ('product_id', '=', b.id),
    #                                                                  ('company_id', '=', self.env.company.id)])
    #             qty_received = sum(purchase_req.mapped('qty_received'))
    #
    #             qty_delivered = sum(del_stock_moves.mapped('quantity_done'))
    #
    #             qty_onhand = qty_received - qty_delivered
    #
    #             record = self.env['code.engine.report'].create({'date_added': d,
    #                                                             'brand_id': b.id,
    #                                                             'available': sum(d_monitors.mapped('available')),
    #                                                             'sold': sum(d_monitors.mapped('sold')),
    #                                                             'expired': sum(d_monitors.mapped('expired')),
    #                                                             'uploaded': sum(d_monitors.mapped('uploaded')),
    #                                                             'qty_onhand': qty_onhand,
    #                                                             'qty_delivered': qty_delivered,
    #                                                             'qty_received': qty_received,
    #                                                             })
    #             domain_list.append(record.id)
    #     return {
    #         'name': _('Block Code Report Analysis'),
    #         'view_type': 'pivot',
    #         'view_mode': 'pivot,tree',
    #         'domain': [('id', 'in', domain_list)],
    #         'res_model': 'code.engine.report',
    #         'type': 'ir.actions.act_window',
    #         'target': 'current'
    #     }
