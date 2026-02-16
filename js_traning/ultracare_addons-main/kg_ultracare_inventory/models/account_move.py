from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import date


class AccountMove(models.Model):
    _inherit = 'account.move'

    do_grn_description = fields.Text(string="Do/GRN Description")

    @api.model
    def create(self, vals):
        res = super(AccountMove, self).create(vals)
        return res


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _prepare_invoice(self):
        res = super(SaleOrder, self)._prepare_invoice()
        picking_grn = self.invoice_ids.mapped('picking_id').mapped('do_grn_description')
        print("picking_id", picking_grn)
        # if picking_id:
        #     grn_des = "\n".join(self.picking_ids.mapped('do_grn_description'))
        #     res.update({
        #         'do_grn_description': grn_des,
        #     })
        return res



