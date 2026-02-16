# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class MaterialPurchaseRequisition(models.Model):
    _inherit = "material.purchase.requisition"

    branch_id = fields.Many2one("res.branch", string='Branch', store=True, readonly=False,
                                domain="[('company_id', '=', company_id)]")
    branch_transfer_ids = fields.One2many('branch.transfer', 'material_id')

    @api.onchange('branch_id')
    def onchange_branch_location(self):
        if self.branch_id and self.branch_id.location_id:
            self.issue_location = self.branch_id.location_id.id

    def action_branch_transfer(self):
        orderline = []
        for order in self:
            so_company = order.company_id if order.company_id else self.env.company
            branch_ids = self.env.user.branch_ids
            branch = branch_ids.filtered(
                lambda branch: branch.company_id == so_company)
            if branch:
                branch_id = branch.ids[0]
            else:
                raise ValidationError("Add Branches for this user")

            for line in order.requisition_line_ids:
                if line.product_id:
                    product = line.product_id.id
                    qty = line.qty
                    orderline.append((0, 0, {
                        'product_id': product,
                        'qty': qty
                    }))

            branch_transfer = self.env['branch.transfer'].sudo().create({
                'partner_id': self.employee_id.user_partner_id.id,
                'branch_from_id': self.branch_id.id,
                'branch_to_id': branch_id,
                'picking_type_id': self.env.ref('multi_branch_base.stock_picking_branch').id,
                'branch_picking_line_ids': orderline
            })
            self.write({
                'branch_transfer_ids': [(4, branch_transfer.id)]
            })

    # def action_transfer(self):
    #     """ Redirect action for show Transfer"""
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Branch Transfer',
    #         'view_mode': 'tree,form',
    #         'res_model': 'stock.picking',
    #         'domain': [('id', 'in', self.branch_transfer_ids.ids)],
    #
    #     }
    #
    # def compute_count(self):
    #     for record in self:
    #         record.transfer_count = self.env['branch.transfer'].search_count(
    #             [('id', 'in', self.branch_transfer_ids.ids)])


class PurchaseRequisition(models.Model):
    _inherit = "purchase.requisitions"

    def _get_branch_domain(self):
        """methode to get branch domain"""
        company = self.env.company
        branch_ids = self.env.user.branch_ids
        branch = branch_ids.filtered(
            lambda branch: branch.company_id == company)
        return [('id', 'in', branch.ids)]

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                readonly=False,
                                domain=_get_branch_domain)