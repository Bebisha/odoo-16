from datetime import datetime

from odoo import fields, models, tools, _, api


class YggGiftReport(models.Model):
    _name = 'ygg.gift.report'

    brand_id = fields.Many2one('product.product', string="Brand")
    retailer_id = fields.Many2one('res.partner', string="Retailer", domain="[('supplier_rank', '>', 0)]")
    date = fields.Date("Date")
    core_product_id = fields.Many2one('core.products', string="Core Product")
    gift_id = fields.Integer('Gift ID')
    order_id = fields.Integer('Order ID')
    order_line_id = fields.Integer('Order Line ID')
    amount = fields.Float("Amount")
    commission_amount = fields.Float("Commission")

    @api.onchange('brand_id')
    def _onchange_product(self):
        self.retailer_id = self.brand_id.retailer_id.id

    def load_gift_report_details(self):
        domain_list = []
        reports = self.env['ygg.gift.report'].search([])
        if reports:
            reports.unlink()
        ecom_gifts = self.env['ecom.gifts'].search([])
        core_products = ecom_gifts.mapped('core_product_id')
        for c in list(set(core_products)):
            c_ecom_gifts = ecom_gifts.filtered(lambda x: x.core_product_id.id == c.id)
            brands = c_ecom_gifts.mapped('product_id')
            for b in list(set(brands)):
                b_ecom_gifts = c_ecom_gifts.filtered(lambda x: x.product_id.id == b.id)
                amount = sum(b_ecom_gifts.mapped('base_amount'))
                record = self.env['ygg.gift.report'].create({'date': False,
                                                             'brand_id': b.id,
                                                             'retailer_id': b.retailer_id.id,
                                                             'core_product_id': c.id,
                                                             'gift_id': False,
                                                             'order_id': False,
                                                             'order_line_id': False,
                                                             'amount': amount,
                                                             'commission_amount': False,
                                                                })
                domain_list.append(record.id)
        return {
            'name': _('Gift Report Analysis'),
            'view_type': 'pivot',
            'view_mode': 'pivot,tree',
            'domain': [('id', 'in', domain_list)],
            'res_model': 'ygg.gift.report',
            'type': 'ir.actions.act_window',
            'target': 'current'
        }