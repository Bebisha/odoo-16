from odoo import _, api, fields, models

import logging

from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    restrict_product_limit = fields.Boolean(string="Restrict Product Limit")
    product_limit = fields.Integer(string="Product Limit")

class ProductProduct(models.Model):
    _inherit = 'product.product'

    # restrict_product_limit = fields.Boolean(string="Restrict Product Limit")
    product_limit = fields.Integer(string="Product Limit")


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _cart_update(self, product_id=None, line_id=None, add_qty=0, set_qty=0, **kwargs):
        res = super()._cart_update(product_id=product_id, line_id=line_id,
                                   add_qty=add_qty, set_qty=set_qty, **kwargs)

        product = self.env['product.product'].browse(product_id)
        partner = self.partner_id
        limit = product.product_limit or 0

        if limit > 0:
            confirmed_orders = self.env['sale.order'].sudo().search([
                ('partner_id', '=', partner.id),
                ('state', 'in', ['sale', 'done']),
            ])
            already_purchased = sum(
                confirmed_orders.mapped('order_line').filtered(
                    lambda l: l.product_id.id == product.id
                ).mapped('product_uom_qty')
            )
            new_total = res.get('quantity', 0) + already_purchased
            if new_total > limit:
                # rollback by resetting quantity to allowed
                allowed = max(limit - already_purchased, 0)
                res['warning'] = _("⚠️ You cannot purchase more than %s units. "
                                   "Already bought %s.") % (limit, already_purchased)
                res['quantity'] = allowed
                res['cart_quantity'] = allowed
        return res

    def action_confirm(self):
        for order in self:
            for line in order.order_line:
                product = line.product_id
                if product.product_limit:
                    past_qty = self.env['sale.order.line'].search_read([
                        ('order_id.partner_id', '=', order.partner_id.id),
                        ('order_id.state', 'in', ['sale', 'done']),
                        ('product_id', '=', product.id),
                    ], ['product_uom_qty'])
                    total_prev_qty = sum(p['product_uom_qty'] for p in past_qty)

                    total_qty = total_prev_qty + line.product_uom_qty

                    if total_qty > product.product_limit:
                        raise UserError(_(
                            "You cannot purchase more than %(limit)s units of '%(product)s'.\n"
                            "You already purchased %(prev)s and are now trying to add %(new)s."
                        ) % {
                                            'limit': product.product_limit,
                                            'product': product.display_name,
                                            'prev': total_prev_qty,
                                            'new': line.product_uom_qty,
                                        })

        return super().action_confirm()



