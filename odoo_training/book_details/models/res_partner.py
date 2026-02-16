from odoo import models, fields


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_book_owner = fields.Boolean(string='Is Book Owner')
    invoice = fields.Boolean(string='Invoice')
    delivery_note = fields.Boolean(string='DN')

    reservation_count_ids = fields.One2many('product.reservation', 'customer_id', string='Reservation Count')
    book_details_ids = fields.One2many('books.details', 'related_partner_id', string='Book Details invoice')
    reservation_count = fields.Integer(string="Reservation count", compute='compute_reservation_count')



    def compute_reservation_count(self):
        for rec in self:
            rec.reservation_count = len(rec.reservation_count_ids)

    def action_view_reservation_count(self):
        return {
            'name': 'Reservation Count',
            'res_model': 'product.reservation',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            # 'context': {},
            'domain': [('customer_id', '=', self.id)],
            'target': 'current',
        }

    def action_view_reservations(self):
        return {
            'name': 'Product Reservation',
            'res_model': 'product.reservation',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'domain': [('customer_id', '=', self.id)],
            'target': 'current',
            # 'context': {
            #     'default_product_reservation_id': self.id,
            # },
        }

    # def delivery_order(self):
    #
    #     order_line = []
    #
    #     for line in self.reservation_count_ids.order_line_ids:
    #         int_transfer = (0, 0, {
    #             'name': line.product_id.name,
    #             'product_id': line.product_id.id,
    #             'product_uom_qty': line.quantity,
    #             'location_id': self.reservation_count_ids.source_location_id.id,
    #             'location_dest_id': self.reservation_count_ids.source_location_id.id,
    #         })
    #         order_line.append(int_transfer)
    #         print('order_line-------------', order_line)
    #
    #         x = self.env['stock.picking'].create({
    #             'location_id': self.reservation_count_ids.source_location_id.id,
    #             'location_dest_id': self.reservation_count_ids.source_location_id.id,
    #             'move_ids_without_package': order_line,
    #             'picking_type_id': self.env.ref('stock.picking_type_out').id,
    #         })
    #         return {
    #                 'type': 'ir.actions.act_window',
    #                 'res_model': 'stock.picking',
    #                 'view_mode': 'form',
    #                 'view_type': 'form',
    #                 'res_id': x.id,
    #                 'target': 'current',
    #
    #             }

    # def delivery_order(self):
    #     order_line = []
    #     for rec in self.book_details_ids:
    #         products = self.env['product.product'].search([
    #             ('related_book_id', '=', rec.ids),
    #         ])
    #         for record in products:
    #             int_transfer = (0, 0, {
    #                 'location_id': rec.source_location_id.id,
    #                 'location_dest_id': rec.source_location_id.id,
    #                 'name': record.name,
    #                 'product_id': record.id,
    #             })
    #             order_line.append(int_transfer)
    #     delivery_order = self.env['stock.picking'].create({
    #         'location_id': self.book_details_ids.source_location_id.id,
    #         'location_dest_id': self.book_details_ids.source_location_id.id,
    #         'picking_type_id': self.env.ref('stock.picking_type_out').id,
    #         "move_ids_without_package": int_transfer})
    #
    #     return {
    #         "type": "ir.actions.act_window",
    #         "res_model": "stock.picking",
    #         "view_mode": "form",
    #         "view_type": "form",
    #         "res_id": delivery_order.id,
    #         "target": "current",
    #     }

    def delivery_order(self):
        opt_line = []
        for rec in self.book_details_ids:
            products = self.env['product.product'].search([
                ('related_book_id', '=', rec.ids),
            ])
            for record in products:
                op_line = (0, 0, {
                    'location_id': self.property_stock_customer.id,
                    'location_dest_id': self.property_stock_customer.id,
                    'name': record.name,
                    'product_id': record.id,
                })
                opt_line.append(op_line)
        del_or = self.env['stock.picking'].create({
                'location_id': self.property_stock_customer.id,
                'picking_type_id': self.env.ref('stock.picking_type_out').id,
                "move_ids_without_package": opt_line})
        return {
            "type": "ir.actions.act_window",
            "res_model": "stock.picking",
            "view_mode": "form",
            "view_type": "form",
            "res_id": del_or.id,
            "target": "current",
        }



    # def create_invoice(self):
    #     order_line = []
    #     for line in self.reservation_count_ids.order_line_ids:
    #         vals = (0, 0, {
    #             'product_id': line.product_id.id,
    #             'quantity': line.quantity,
    #             'price_unit': line.unit,
    #             'price_subtotal': line.amount,
    #
    #         })
    #         order_line.append(vals)
    #     print('order_line-------------', order_line)
    #     x = self.env['account.move'].create({
    #         'partner_id': self.id,
    #         'move_type': 'out_invoice',
    #         "invoice_line_ids": order_line})
    #     print('xxxxxxxx--------------------', x)
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'account.move',
    #         'view_mode': 'form',
    #         'view_type': 'form',
    #         'res_id': x.id,
    #         'target': 'current',
    #
    #     }

    def create_invoice(self):
        order_line = []
        print('product_id', self.book_details_ids)
        for rec in self.book_details_ids:
            products = self.env['product.product'].search([
                ('related_book_id', '=', rec.ids),
            ])
            for record in products:
                print(record)
                print(record.name)
                vals = (0, 0, {
                    'product_id': record.id,
                })
                order_line.append(vals)
            print(order_line)
        x = self.env["account.move"].create({
            "partner_id": self.book_details_ids.related_partner_id.id,
            "move_type": "out_invoice",
            "invoice_line_ids": order_line,
        })
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "form",
            "view_type": "form",
            "res_id": x.id,
            "target": "current",
        }

