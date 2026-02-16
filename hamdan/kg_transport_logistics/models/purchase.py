# -*- coding: utf-8 -*-

from odoo import models, fields, _, api

from odoo.exceptions import UserError, ValidationError


class MaterialRequisitionInherit(models.Model):
    _inherit = "material.purchase.requisition"

    petty_cash_based = fields.Boolean(string='Petty Cash Based', default=False)
    is_transport = fields.Boolean(string="Is Transport", related='company_id.transport')
    jobcard_number = fields.Many2one('job.card', string='Job Card', domain="[('is_requisition', '=', False)]", copy=False)
    vehicle_id = fields.Many2one('fleet.vehicle', string='Vehicle Info', help='Info of the Vehicle',
                                 related='jobcard_number.vehicle_id', copy=True, readonly=False)
    issue_against = fields.Selection(selection_add=[
        ('fleet', 'Fleet'),
    ], )

    @api.onchange('issue_against', 'vehicle_id')
    def _onchange_fleet_issue_against(self):
        # res = super(MaterialRequisitionInherit, self)._onchange_issue_against()
        if self.issue_against == 'fleet':
            if not self.vehicle_id and not self.vehicle_id.fleet_location_id:
                raise UserError('Fleet or Location for Fleet is not set')
            self.issue_location = self.vehicle_id.fleet_location_id
            self.is_issue_location_readonly = True
            return {'domain': {'issue_location': [('is_fleet', '=', True)]}}

        # return res

    @api.onchange('jobcard_number')
    def onchange_jobcard_number(self):
        if self.jobcard_number:
            selected_mr = self.env['material.purchase.requisition'].search(
                [('state', '!=', 'cancel'), ('jobcard_number', '=', self.jobcard_number.id)])
            if selected_mr:
                raise UserError("Job card already selected in other material requisition !")

    # def create_material_issue(self):
    #     """ Helps to create material issue for mR"""
    #     stock_picking_obj = self.env['stock.picking']
    #     stock_move_obj = self.env['stock.move']
    #     stock_picking_type_obj = self.env['stock.picking.type']
    #     for requisition in self:
    #         for_picking = []
    #         for_delivery = []
    #         purchase_req_id = self.env['purchase.requisitions'].search([('requisition_id', '=', self.id)])
    #         # if purchase_req_id:
    #         #     if not purchase_req_id.state == 'done':
    #         #         raise UserError(_("You cannot Create Material Issue Without Processing the Purchase Requisition"))
    #         if not requisition.is_done:
    #             raise UserError(_("Please get the Material Request Approved before Confirmation"))
    #         for line in requisition.requisition_line_ids:
    #             if line.product_id and line.qty:
    #                 for_delivery.append({'product_id': line.product_id.id, 'line': line})
    #                 product_onhand = line.product_id.qty_available
    #                 for_picking.append({'product_id': line.product_id.id, 'line': line})
    #         if for_picking:
    #             picking_type_id = stock_picking_type_obj.search(
    #                 [('code', '=', 'internal'), ('company_id', '=', requisition.company_id.id or False),
    #                  ('is_material_issue', '=', True)],
    #                 order="id desc", limit=1)
    #             if not picking_type_id:
    #                 raise ValidationError(
    #                     _('Create a Operation Type for Material Issue .'))
    #             picking_created = False
    #             stock_picking = False
    #             for item in for_picking:
    #                 line = item['line']
    #                 val = {
    #                     'partner_id': line.vendor_id.id,
    #                     'picking_type_id': picking_type_id.id,
    #                     'company_id': requisition.env.user.company_id.id,
    #                     'requisition_picking_id': requisition.id,
    #                     'location_id': picking_type_id.default_location_src_id.id or line.vendor_id.property_stock_supplier.id,
    #                     'location_dest_id': picking_type_id.default_location_dest_id.id,
    #                     'origin': requisition.sequence,
    #                     'vehicle_id': requisition.vehicle_id.id
    #                 }
    #                 if not picking_created:
    #                     stock_picking = stock_picking_obj.sudo().create(val)
    #                     picking_created = True
    #                 qty = line.qty
    #                 if qty > line.product_id.qty_available:
    #                     qty = line.product_id.qty_available
    #                 if stock_picking and qty > 0:
    #                     pic_line_val = {
    #                         'partner_id': line.vendor_id.id,
    #                         'name': line.product_id.name,
    #                         'product_id': line.product_id.id,
    #                         'product_uom_qty': qty,
    #                         'product_uom': line.uom_id.id,
    #                         'location_id': picking_type_id.default_location_src_id.id or line.vendor_id.property_stock_supplier.id,
    #                         'location_dest_id': picking_type_id.default_location_dest_id.id,
    #                         'picking_id': stock_picking.id,
    #                         'origin': requisition.sequence,
    #                         'requisition_line_id': line.id,
    #                     }
    #                     stock_move_obj.create(pic_line_val)
    #         requisition.write({
    #             # 'state': 'material_issue',
    #             # 'is_material_issued': True,
    #         })

    @api.onchange('jobcard_number')
    def _onchange_jobcard_number(self):
        if self.jobcard_number:
            vals = [(5, 0, 0)]
            for rec in self.jobcard_number.job_card_dtl:
                vals.append((0, 0, {
                    'product_id': rec.product_id.id,
                    'description': rec.description,
                    'qty': rec.qty,
                    'jc_qty': rec.qty,
                    'uom_id': rec.uom_id.id,
                }))
            self.update({'requisition_line_ids': vals,
                         'vehicle_no': self.jobcard_number.vehicle_no})

    def write(self, vals):
        res = super(MaterialRequisitionInherit, self).write(vals)
        if self.jobcard_number:
            if any(line.qty != self.jobcard_number.job_card_dtl.filtered(
                    lambda x: x.product_id.id == line.product_id.id).qty for line in self.requisition_line_ids):
                raise UserError(
                    "Adding additional products or increasing the requisition quantity of existing products is not allowed!")
        return res


class RequisitionLineInherited(models.Model):
    _inherit = "requisition.line"

    jc_qty = fields.Float(string='Job card Qty')

    # @api.onchange('')


class PurchaseOrderInherit(models.Model):
    _inherit = 'purchase.order'

    petty_cash_based = fields.Boolean(string='Petty Cash Based', default=False)
    quotation_id = fields.Many2one("transport.quotation", "Quotation Ref")
    is_transport = fields.Boolean(string="Is Transport", related='company_id.transport')
