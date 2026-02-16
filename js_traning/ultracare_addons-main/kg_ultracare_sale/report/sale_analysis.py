from odoo import fields, models


class SaleReportInh(models.Model):
    _inherit = 'sale.report'

    sale_location = fields.Many2one('sale.location')
    sale_dest_location = fields.Many2one('sale.destination.location')
    product_group = fields.Many2one("product.group")

    def _select_sale(self):
        res = super(SaleReportInh, self)._select_sale()
        select_str = res + """,s.sale_location as  sale_location, s.destination_location as sale_dest_location, t.product_group as product_group"""
        return select_str

    def _group_by_sale(self):
        res = super(SaleReportInh, self)._group_by_sale()
        group_by_sale_str = res + """,t.id"""
        return group_by_sale_str
