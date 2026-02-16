from ast import literal_eval

from odoo import http
from odoo.http import request
import datetime
from datetime import date, timedelta, time
from odoo.addons.website_sale.controllers.main import WebsiteSale

from werkzeug.utils import redirect
from odoo.tools.safe_eval import pytz


class WebsiteSaleCustom(WebsiteSale):

    @http.route(['/shop/<model("product.template"):product>'], type='http', auth="public", website=True, sitemap=True)
    def product(self, product, category='', search='', **kwargs):
        if not request.env.user or request.env.user._is_public():
            return redirect('/web/login?redirect=' + request.httprequest.path)

        return request.render("website_sale.product", self._prepare_product_values(product, category, search, **kwargs))

    # @http.route(['/shop/cart/update_json'], type='json', auth="public", website=True)
    # def cart_update_json(self, product_id, line_id=None, add_qty=None, set_qty=None, **kw):
    #     partner = request.env.user.partner_id.sudo()
    #     product = request.env['product.product'].sudo().browse(int(product_id))
    #
    #     order = request.website.sale_get_order(force_create=1)
    #     line = order.order_line.filtered(lambda l: l.product_id.id == product.id)
    #     current_qty = line.product_uom_qty if line else 0
    #
    #     new_qty = float(set_qty) if set_qty is not None else current_qty + (float(add_qty) if add_qty else 0)
    #
    #     if product.product_limit:
    #         if new_qty > partner.product_limit:
    #
    #
    #             return {
    #                 'warning': ('You cannot add more than %s units of this product.' % product.product_limit),
    #                 'cart_quantity': current_qty,
    #                 'line_id': line_id,
    #             }

        return super(WebsiteSaleCustom, self).cart_update(
            product_id=product_id, add_qty=add_qty, set_qty=set_qty, **kw
        )


    @http.route('/shop/product/get_limit', type='json', auth='public', website=True)
    def get_product_limit(self, product_id):
        """Return product limit + already purchased count for current partner"""
        product = request.env['product.product'].sudo().browse(int(product_id))
        partner = request.env.user.partner_id
        product_limit = product.product_limit or 0

        # ✅ Count how many already purchased in confirmed/done orders
        confirmed_orders = request.env['sale.order'].sudo().search([
            ('partner_id', '=', partner.id),
            ('state', 'in', ['sale', 'done']),
        ])
        already_purchased = sum(
            confirmed_orders.mapped('order_line').filtered(
                lambda l: l.product_id.id == product.id
            ).mapped('product_uom_qty')
        )

        return {
            "limit": product_limit,
            "already_purchased": already_purchased,
            "remaining": max(product_limit - already_purchased, 0),
        }

    @http.route('/shop/cart/check_limits', type='json', auth="public", website=True)
    def check_cart_limits(self):
        order = request.website.sale_get_order()
        if not order:
            return {'blocked': False}

        for line in order.order_line:
            product = line.product_id
            limit = product.product_limit or 0
            if limit > 0:
                confirmed_orders = request.env['sale.order'].sudo().search([
                    ('partner_id', '=', order.partner_id.id),
                    ('state', 'in', ['sale', 'done']),
                ])
                already_purchased = sum(
                    confirmed_orders.mapped('order_line').filtered(
                        lambda l: l.product_id.id == product.id
                    ).mapped('product_uom_qty')
                )
                new_total = already_purchased + line.product_uom_qty
                if new_total > limit:
                    return {
                        'blocked': True,
                        'message': (
                            "⚠️ You cannot proceed to checkout.\n\n"
                            "Product: %s\n"
                            "Limit: %s\n"
                            "Already purchased: %s\n"
                            "In cart: %s"
                        ) % (product.display_name, limit, already_purchased, line.product_uom_qty)
                    }

        return {'blocked': False}
