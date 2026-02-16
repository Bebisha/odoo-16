# -*- coding: utf-8 -*-

from odoo import models, fields, SUPERUSER_ID, _, api
from datetime import datetime, time
from odoo.exceptions import RedirectWarning, UserError, ValidationError


class StockOrderPoint(models.Model):
    _inherit = 'stock.warehouse.orderpoint'

    def action_replenish(self):
        """ Created MR for Company is Transport"""
        if self.company_id.transport and not self.product_id.seller_ids:
            types = self.env['stock.picking.type'].search(
                [('code', '=', 'incoming'), ('warehouse_id.company_id', '=', self.company_id.id)], limit=1)
            requisition = self.env['material.purchase.requisition'].create({
                'picking_type_id': types.id,
                'requisition_line_ids': [
                    (0, 0, {
                        'qty': self.qty_to_order,
                        'product_id': self.product_id.id,
                        'description': self.product_id.name,

                    })
                ]

            })
        else:
            now = datetime.now()
            try:
                self._procure_orderpoint_confirm(company_id=self.env.company)
            except UserError as e:
                if len(self) != 1:
                    raise e
                raise RedirectWarning(e, {
                    'name': self.product_id.display_name,
                    'type': 'ir.actions.act_window',
                    'res_model': 'product.product',
                    'res_id': self.product_id.id,
                    'views': [(self.env.ref('product.product_normal_form_view').id, 'form')],
                    'context': {'form_view_initial_mode': 'edit'}
                }, _('Edit Product'))
            notification = False
            if len(self) == 1:
                notification = self.with_context(written_after=now)._get_replenishment_order_notification()
            # Forced to call compute quantity because we don't have a link.
            self._compute_qty()
            self.filtered(
                lambda o: o.create_uid.id == SUPERUSER_ID and o.qty_to_order <= 0.0 and o.trigger == 'manual').unlink()
            return notification


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    is_material_issue = fields.Boolean("Is material Issue", compute="_compute_is_material_issue", default=False)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Info', help='Info of the Vehicle', copy=True)
    is_transport = fields.Boolean('Transport', related="company_id.transport")
    branch_transfer_id = fields.Many2one('branch.transfer', string="Branch Transfer")

    @api.depends('picking_type_id.is_material_issue')
    def _compute_is_material_issue(self):
        for rec in self:
            if rec.picking_type_id.is_material_issue:
                rec.is_material_issue = True
            else:
                rec.is_material_issue = False

    # def button_validate(self):
    #     for i in self.move_ids:
    #         # if i.product_uom_qty < i.quantity_done:
    #         #     raise ValidationError("Done quantity is more than the demand quantity.")
    #     res = super(StockPicking, self).button_validate()
    #     return res
