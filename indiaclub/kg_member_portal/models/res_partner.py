from odoo import _, api, fields, models
from datetime import datetime


class ResPartner(models.Model):
    _inherit = 'res.partner'

    membership_product_ids = fields.One2many('member.product', 'partner_id', string='Membership Products')

    def _get_membership_product(self, product_id):
        # membership_products = self.membership_product_ids.filtered(lambda p: p.product_id.id == product_id.id)
        membership_products = self.membership_type_id.filtered(lambda p: p.prod_id.id == product_id.id)
        if membership_products:
            return {
                'product_id': membership_products[0].prod_id,
                # 'price': membership_products[0].price_unit,
                'price': membership_products[0].prod_id.lst_price,
                'is_membership_product': True,
                'is_required': membership_products[0].is_required_in_portal,
            }
        # return {
        #     'product_id': product_id,
        #     'price': product_id.list_price,
        #     'is_membership_product': False,
        #     'is_required': False,
        # }
