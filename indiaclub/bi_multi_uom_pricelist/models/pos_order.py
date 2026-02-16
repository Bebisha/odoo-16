from odoo import models, fields, api, _


class KGPosOrderLine(models.Model):
    _inherit = "pos.order.line"

    product_uom_id = fields.Many2one('uom.uom', string='Product UoM',compute='compute_uom_id', related=False,)

    @api.depends('order_id.pricelist_id', 'product_id')
    def compute_uom_id(self):
        for rec in self:
            if rec.order_id.pricelist_id:
                matched_item = next(
                    (item for item in rec.order_id.pricelist_id.item_ids
                     if item.product_tmpl_id == rec.product_id.product_tmpl_id),
                    None
                )
                if matched_item:
                    rec.product_uom_id = matched_item.uom_id.id
                else:
                    rec.product_uom_id = rec.product_id.uom_id.id
            else:
                rec.product_uom_id = rec.product_id.uom_id.id

    # @api.depends('order_id.pricelist_id', 'product_id')
    # def compute_uom_id(self):
    #     for record in self:
    #         if record.order_id.pricelist_id:
    #             for item in record.order_id.pricelist_id.item_ids:
    #                 if record.product_id.product_tmpl_id == item.product_tmpl_id:
    #                     record.product_uom_id = item.uom_id.id
    #                     break
    #                 else:
    #                     record.product_uom_id = record.product_id.uom_id[:1].id
    #         else:
    #             record.product_uom_id = record.product_id.uom_id[:1].id

    def _export_for_ui(self, orderline):
        res = super()._export_for_ui(orderline)
        res.update({'product_uom_id': orderline.product_uom_id.id})
        return res

