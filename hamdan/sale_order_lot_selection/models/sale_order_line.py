from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.onchange('product_id')
    def _onchange_lot_domain(self):
        """Function to return product lots only from warehouse locations"""
        for rec in self:
            quants = self.env['stock.quant'].sudo().search([
                ('product_id', '=', rec.product_id.id),
                ('location_id', '=', rec.order_id.branch_id.location_id.id),
                ('company_id', '=', rec.company_id.id),
            ])
            lots = [quant.lot_id.id for quant in quants if quant.available_quantity > 0]
            return {'domain': {'lot_id': [('id', 'in', lots)]}}

    lot_id = fields.Many2one(
        "stock.lot",
        "Lot",
        copy=False,
        # compute="_compute_lot_id",
        store=True,
        readonly=False,
    )

    def _prepare_procurement_values(self, group_id=False):
        vals = super()._prepare_procurement_values(group_id=group_id)
        if self.lot_id:
            vals["restrict_lot_id"] = self.lot_id.id
        return vals

    @api.depends("product_id")
    def _compute_lot_id(self):
        for sol in self:
            if sol.product_id != sol.lot_id.product_id:
                sol.lot_id = False
