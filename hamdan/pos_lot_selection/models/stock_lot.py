# Copyright 2022 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)


from odoo import api, models, fields
from odoo.tools import float_compare


class ProductionLot(models.Model):
    _inherit = "stock.lot"

    pos_display_name = fields.Char(string="pos display name", compute='compute_display_name_in_pos')

    def name_get(self):
        result = []
        for rec in self:
            result.append((rec.id, '%s (%s)' % (rec.name, int(rec.product_qty))))
        return result

    @api.model
    def get_available_lots_for_pos(self, product_id, company_id, session):
        company = self.env.company
        session_obj = self.env['pos.session'].sudo().browse(session.get('id'))
        location_id = session_obj.branch_id.location_id.id if session_obj.branch_id.location_id else None
        quants_lst = []
        if location_id:
            quants = self.env['stock.quant'].sudo().search([
                ('product_id', '=', product_id),
                ('location_id', '=', location_id),
                ('quantity', '>', 0),
                "|",
                ["company_id", "=", company.id],
                ["company_id", "=", False],
            ])
            for quant in quants:
                quants_lst.append([quant.lot_id.name,"{} [OnHand-qty {} Available-qty {}]".format(quant.lot_id.name,quant.quantity, quant.available_quantity, )])

        return quants_lst

    def lot_qty_check(self, args):
        """
            Summary:
                This function is used for finding whether the lot's alert date
            Args:
                args (list): The lot number

        """
        lots = self.env['stock.lot'].search([('name', '=', args[0]), ('product_id', '=', self.id)])
        data = lots.product_qty
        return data

    def compute_display_name_in_pos(self):
        for rec in self:
            rec.pos_display_name = rec.name + " ({}) ".format(rec.product_qty)
