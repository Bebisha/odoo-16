from odoo import models, fields, api, _
from odoo.exceptions import UserError


class RequisitionLine(models.Model):
    _inherit = "requisition.line"

    maintenance_id = fields.Many2one('property.maintenance', string='Maintenance')
    workorder_id = fields.Many2one('maintenance.work.order', string='Work Order')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    work_order_line_id = fields.Many2one('work.order.line', string="Work Line")


class MaterialRequisition(models.Model):
    _inherit = "material.purchase.requisition"

    unit_id = fields.Many2one('property.unit', string="Unit")
    project_id = fields.Many2one('property.project', string="Project")
    property_id = fields.Many2one('property.master', string="Property")
    is_real_estate = fields.Boolean('Is realestate', related='company_id.real_estate')
    workorder_id = fields.Many2one('maintenance.work.order', string='Work Order', copy=False)
    complaints_id = fields.Many2one('property.maintenance', readonly=True)
    issue_against = fields.Selection(selection_add=[
        ('unit', 'Unit'), ('property', 'Property'), ('project', 'Project')
    ], )

    @api.onchange('issue_against', 'unit_id', 'project_id', 'property_id')
    def _onchange_unit_id_issue_against(self):
        # res = super(MaterialRequisition, self)._onchange_issue_against()
        if self.issue_against == 'unit':
            if not self.unit_id and not self.unit_id.unit_location:
                raise UserError('Unit or Location for issue in Unit is not set')
            self.issue_location = self.unit_id.unit_location.id
            self.is_issue_location_readonly = True
            return {'domain': {'issue_location': [('is_property', '=', True)]}}
        elif self.issue_against == 'property':
            if not self.property_id or not self.property_id.property_location:
                raise UserError('Property or Location for issue in Property is not set')
            self.issue_location = self.property_id.property_location.id
            self.is_issue_location_readonly = True
            return {'domain': {'issue_location': [('is_property', '=', True)]}}
        elif self.issue_against == 'project':
            if not self.project_id or not self.project_id.project_location:
                raise UserError('Project or Location for issue in Project is not set')
            self.issue_location = self.project_id.project_location.id
            self.is_issue_location_readonly = True
            return {'domain': {'issue_location': [('is_property', '=', True)]}}

    @api.onchange('unit_id', 'property_id')
    def onchange_unit_property(self):
        self.project_id = False
        if self.unit_id:
            self.property_id = self.unit_id.property_id.id
        if self.property_id:
            self.project_id = self.property_id.project_id.id

    def action_show_units(self):
        if self.unit_id:
            self.ensure_one()
            return {
                'type': 'ir.actions.act_window',
                'name': 'Stock',
                'view_mode': 'tree,form',
                'res_model': 'stock.picking',
                'domain': [('unit_id', '=', self.unit_id.id)],
                'context': "{'create': False}"
            }
        else:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'danger',
                    'title': _("No unit"),
                    'message': _("Choose A Unit"),
                    'sticky': False,
                }}


class PurchaseRequisition(models.Model):
    _inherit = "purchase.requisitions"

    unit_id = fields.Many2one('property.unit', string="Unit")
    property_id = fields.Many2one('property.master', string="Property")
    is_real_estate = fields.Boolean('Is realestate', default=False, compute="_compute_is_real_estate")

    @api.depends('company_id')
    def _compute_is_real_estate(self):
        for rec in self:
            if rec.company_id.real_estate:
                rec.is_real_estate = True
            else:
                rec.is_real_estate = False
