from odoo import fields, models, api


class MrpReportInherit(models.Model):
    _inherit = 'mrp.report'

    product_category = fields.Many2one("product.category", related='product_id.categ_id', string="Product Category",store=True)
    product_group = fields.Many2one("product.group", related='product_id.product_group', string="Product Group",
                                    store=True)

    def _select(self):
        res = super(MrpReportInherit,self)._select()
        select_str = res+""",mo.product_category AS product_category,mo.product_group AS product_group"""
        return select_str


