# -*- coding: utf-8 -*-
import urllib
from odoo.exceptions import UserError, ValidationError
from odoo import models, fields, api, _, tools
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class PropertyMaintenance(models.Model):
    _name = 'property.maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']
    _description = "Property Maintenance/Complaint"
    _rec_name = 'name'

    def _get_work_order_count(self):
        for rec in self:
            mr_ids = self.env['maintenance.work.order'].search([('maintenance_id', '=', rec.id)]).ids
            rec.work_order_count = len(mr_ids)

    @api.depends('material_request_ids')
    def _compute_mr(self):
        if self.workorder_line_ids:
            work = self.workorder_line_ids.mapped('requisition_line_ids').filtered(
                lambda x: not x.requisition_line_id)
            workorder_ids = self.workorder_line_ids.search([('requisition_line_ids', 'in', work.ids)])
            self.write({
                'material_request_ids': [(6, 0, workorder_ids.ids)]
                # self.write({
                #     'material_request_ids': [(6, 0, self.workorder_line_ids.ids)]
            })
        else:
            self.material_request_ids = False

    def _compute_mr_count(self):
        for record in self:
            record.mr_count = self.env['material.purchase.requisition'].search_count(
                [('complaints_id', '=', self.id)])

    name = fields.Char("Name", copy=False, readonly=True, index=True, default='New')
    user_id = fields.Many2one('res.users', 'Responsible', default=lambda self: self.env.user.id)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)
    tenant_id = fields.Many2one('res.partner', 'Tenant')
    vendor_id = fields.Many2one('res.partner', 'Vendor')
    notes = fields.Char('Notes')
    request_date = fields.Datetime("Request Date", default=fields.Date.context_today,
                                   help="Date requested for the maintenance to happen")
    unit_id = fields.Many2one('property.unit', string="Unit",
                              domain=[('stop_date', '=', False)], )
    property_id = fields.Many2one('property.master', string='Property', readonly=False)

    active = fields.Boolean(default=True,
                            help="Set archive to true to hide the maintenance request without deleting it.")
    state = fields.Selection(
        [("draft", "Draft"), ("evaluated", "Evaluated"), ("review", "review"), ('mr_request', 'Material Request'),
         ('work_order', 'Work Order'), ("done", "Completed"), ("cancel", "Cancel")],
        string="Status",
        default="draft",
        readonly=True,
        tracking=True,
    )
    phone = fields.Char("Phone", related='tenant_id.phone', readonly=False)
    fix_type = fields.Selection([('replace', 'Replace'), ('repair', 'Repair')])
    complaint_category_id = fields.Many2one('complaint.category', string='Category')
    technician_id = fields.Many2one('res.partner', string='Technician')
    material_required = fields.Boolean(string='Material Required')
    review_notes = fields.Char('Reviewer Note')
    review_date = fields.Datetime("Review Date")
    assigned_date = fields.Datetime("Request Date")
    requisition_line_ids = fields.One2many('requisition.line', 'maintenance_id', string="Requisition Lines")
    workorder_line_ids = fields.One2many('maintenance.work.order', 'maintenance_id',
                                         string="Complaint/Work order")
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    work_order_count = fields.Integer('WorkOrder Count', compute='_get_work_order_count')
    material_request_ids = fields.Many2many('maintenance.work.order', 'maintenance_wor_rel_2', compute='_compute_mr')
    mr_count = fields.Integer(compute='_compute_mr_count')
    issue_against = fields.Selection([('unit', 'Unit'), ('property', 'Property')], default='unit', copy=False)
    project_id = fields.Many2one('property.project', copy=False)
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True)

    @api.onchange('issue_against')
    def onchange_issue_against(self):
        if self.issue_against == 'property':
            self.unit_id = False
            self.property_id = False

        if self.issue_against == 'unit':
            self.property_id = False

    @api.onchange('unit_id', 'property_id')
    def onchange_unit_property(self):
        self.project_id = False
        if self.unit_id:
            self.property_id = self.unit_id.property_id.id
        if self.property_id:
            self.project_id = self.property_id.project_id.id

    @api.onchange('unit_id', 'issue_against')
    def onchange_tenant_id(self):

        unit_id = self.env['property.contract'].mapped('unit_line').mapped(
            'unit_id').ids
        unit_id = self.env['property.unit'].search([('state', 'in', ['vacant', 'occupied'])]).ids
        tenant = []
        if self.unit_id:
            tenant = self.env['property.contract'].search(
                [('state', '=', 'progres'), ('unit_line.unit_id', '=', self.unit_id.id)]).mapped('customer_id').ids

        self.tenant_id = self.env['res.partner'].search([('id', 'in', tenant)], limit=1).id

        return {'domain': {
            'unit_id': [('id', 'in', unit_id)],
            'tenant_id': [('id', 'in', tenant)],
        }}

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('property.maintenance') or 'New'
        return super(PropertyMaintenance, self).create(vals_list)

    def complaint_action_confirm(self):
        """
        :return:
        """
        self.write({'state': 'work_order'})

    def reset_to_draft(self):
        """
        :return:
        """
        self.write({'state': 'draft'})

    def done(self):
        for rec in self:
            wrk_ords_ids = self.env['maintenance.work.order'].search(
                [('maintenance_id', '=', rec.id)])
            if wrk_ords_ids and any(line.state not in ['done', 'cancel'] for line in wrk_ords_ids):
                raise UserError('Please Confirm the Work orders ')
            mr_ids = self.env['requisition.line'].search([('maintenance_id', '=', self.id)]).mapped(
                'requisition_id')
            if mr_ids and any(line.state not in ['done', 'cancel'] for line in mr_ids):
                raise UserError('Please Confirm the MR ')

            rec.state = 'done'

    def assign_for_review(self):
        action = self.env['ir.actions.act_window']._for_xml_id('property_management.action_work_order_wizard')
        action['context'] = {'assign_reviewer': True, 'default_maintenance_id': self.id}
        return action

    def assign_work_order(self):
        action = self.env['ir.actions.act_window']._for_xml_id('property_management.action_work_order_wizard')
        action['context'] = {'default_maintenance_id': self.id,
                             'default_technician': self.technician_id.id, 'note': self.review_notes or self.notes}
        return action

    def cancel(self):
        """
        :return:
        """
        for rec in self.env['maintenance.work.order'].search([('maintenance_id', '=', self.id)]):
            rec.cancel()
        self.write({'state': 'cancel'})

    def create_material_request(self):
        types = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming'), ('warehouse_id.company_id', '=', self.company_id.id)], limit=1)
        for line in self.requisition_line_ids:
            line.onchange_product_id()
        requisition = self.env['material.purchase.requisition'].create({
            # 'picking_type_id': types.id,
            'petty_cash_based': True,
            'company_id': self.company_id.id,
            'requisition_responsible_id': self.env.uid,
            'requisition_date': fields.Datetime.now(),
            'requisition_line_ids': [(6, 0, self.requisition_line_ids.ids)]})
        self.write({'state': 'mr_request'})

    def action_view_mr(self):
        """
        :return:
        """
        mr_ids = self.env['requisition.line'].search([('maintenance_id', '=', self.id)]).mapped('requisition_id').ids
        result = {
            "type": "ir.actions.act_window",
            "res_model": "material.purchase.requisition",
            "domain": [('id', 'in', mr_ids)],
            "context": {"create": False},
            "name": _("Purchase Requisition"),
            'view_mode': 'tree,form',
        }
        return result

    def action_view_work_order(self):
        """
        :return:
        """
        wrk_ords_ids = self.env['maintenance.work.order'].search([('maintenance_id', '=', self.id)]).ids
        result = {
            "type": "ir.actions.act_window",
            "res_model": "maintenance.work.order",
            "domain": [('id', 'in', wrk_ords_ids)],
            "context": {"create": False},
            "name": _("Maintenance WorkOrder"),
            'view_mode': 'tree,form',
            # "views": [self.env.ref('maintenance_work_order_form').id, "form"],
        }
        return result

    def create_mr_wizard(self):
        if self.workorder_line_ids:
            action = {
                'type': 'ir.actions.act_window',
                'name': 'Create Material Request',
                'res_model': 'create_mr.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {'default_complaints_id': self.id}
            }
            return action
        else:
            raise ValidationError(_('You have not registered any complaints yet'))

    def get_material_request_smart_button(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Material Request',
            'view_mode': 'tree,form',
            'res_model': 'material.purchase.requisition',
            'domain': [('complaints_id', '=', self.id)],
        }

    def action_show_unit_material_request(self):
        self.ensure_one()
        maintenance_work_order = self.env['maintenance.work.order'].search(
            [('maintenance_id.unit_id', '=', self.unit_id.id)])
        mr_id = self.env['requisition.line'].search([('workorder_id', 'in', maintenance_work_order.ids)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Material Issues',
            'view_mode': 'tree,form',
            'res_model': 'material.purchase.requisition',
            'domain': [('requisition_line_ids', 'in', mr_id.ids)],
            'context': "{'create': False}"
        }

    def action_show_property_material_request(self):
        self.ensure_one()
        maintenance_work_order = self.env['maintenance.work.order'].search(
            [('maintenance_id.issue_against', '=', 'property'),
             ('maintenance_id.property_id', '=', self.property_id.id)])
        mr_id = self.env['requisition.line'].search([('workorder_id', 'in', maintenance_work_order.ids)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Material Issues',
            'view_mode': 'tree,form',
            'res_model': 'material.purchase.requisition',
            'domain': [('requisition_line_ids', 'in', mr_id.ids)],
            'context': "{'create': False}"
        }

    def request(self):
        res = super(PropertyMaintenance, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.approval_state = 'request'
        return res

    # def approve(self):
    #     res = super(PropertyMaintenance, self).approve()
    #     next_approval = self.approvals_json.get('next_approval', False)
    #     if not next_approval:
    #         self.action_confirm()
    #     return res


class ComplaintCategory(models.Model):
    _name = 'complaint.category'
    _description = "Complaint Category"

    name = fields.Char("Name")
    code = fields.Char("Category Code")


class MaintenanceWorkorder(models.Model):
    _name = 'maintenance.work.order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Maintenance WorkOrder"

    def _compute_materia_request_count(self):
        req = self.env['requisition.line']
        for rec in self:
            rec.material_requested = req.search_count([('workorder_id', '=', rec.id)])

    name = fields.Char("Name", copy=False, readonly=True, index=True, default='New')
    complaint = fields.Text("Issue")
    user_id = fields.Many2one('res.users', 'Responsible', default=lambda self: self.env.user.id)
    maintenance_id = fields.Many2one('property.maintenance', string='Complaint No.')
    description = fields.Char('Reason For requisition', copy=False)
    technician = fields.Many2one('res.partner', 'Technician')
    emp_technician_id = fields.Many2one('hr.employee', string='Technician', domain=[('is_technician', '=', True)])
    schedule_date = fields.Datetime("Date", default=fields.Date.context_today)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)
    state = fields.Selection(
        [("draft", "Draft"), ("assigned", "Assigned"), ("hold", "Hold"), ("rejected", "Cancelled"), ("done", "Done")],
        string="Status", default="draft", readonly=True, tracking=True)
    duration = fields.Float("Duration (in Hrs)", help="Duration in hours.")
    material_required = fields.Boolean(string='Material Required')
    requisition_line_ids = fields.One2many('work.order.line', 'workorder_id', string="Requisition Lines")
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    requisition_count = fields.Integer('Requisition Count', compute='_get_requisition_count')
    department_id = fields.Many2one('hr.department', string="Department Responsible")
    # material_request_id = fields.Many2one('material.purchase.requisition', string='Material Request')
    material_requested = fields.Integer(string="Material Requested", compute='_compute_materia_request_count')
    mr_created = fields.Boolean(default=False)
    mr_id = fields.Many2one('material.purchase.requisition')
    date_of_completion = fields.Date('Date of Completion', help="Completion date for work order", copy=False)
    material_ids = fields.One2many('material.purchase.requisition', 'workorder_id',
                                   compute="compute_material_request_ids")

    def compute_material_request_ids(self):
        for rec in self:
            rec.material_ids = False
            mr_ids = self.env['requisition.line'].search([('workorder_id', '=', self.id)]).mapped('requisition_id').ids
            if mr_ids:
                rec.material_ids = [(6, 0, mr_ids)]

    def _get_requisition_count(self):
        for rec in self:
            mr_ids = self.env['requisition.line'].search([('workorder_id', '=', rec.id)]).mapped(
                'requisition_id').ids
            rec.requisition_count = len(mr_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('maintenance.work.order') or 'New'
        return super(MaintenanceWorkorder, self).create(vals_list)

    def create_material_request(self):
        if not self.user_id.employee_id:
            user = self.user_id.name
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'danger',
                    'title': _("No Employee"),
                    'message': _(f"There is no employee related to {user}"),
                    'sticky': False,
                }
            }
        types = self.env['stock.picking.type'].search(
            [('code', '=', 'incoming'), ('warehouse_id.company_id', '=', self.company_id.id)], limit=1)
        if not self.requisition_line_ids:
            raise ValidationError(_("No products for requisition in the line!"))
        else:
            for line in self.requisition_line_ids:
                line.onchange_product_id()
            requisition = self.env['material.purchase.requisition'].create({
                # 'picking_type_id': 2,
                'petty_cash_based': True,
                'company_id': self.company_id.id,
                'requisition_responsible_id': self.env.uid,
                'requisition_date': fields.Datetime.now(),
                'requisition_line_ids': [(6, 0, self.requisition_line_ids.ids)],
                'workorder_id': self.id,
                'reason_for_requisition': self.description,
                'branch_id': self.maintenance_id.branch_id.id,
                'department_res_id': self.department_id.id,
                'employee_id': self.user_id.employee_id.id,

            }),

            self.write({'state': 'hold'})

    def confirm(self):
        """
        :return:
        """
        self.write({'state': 'assigned'})

    def done(self):
        """
        Function to complete the work order
        :return:
        """
        if not self.date_of_completion:
            raise UserError("Please Enter a Date of Completion")
        if self.date_of_completion < self.schedule_date.date():
            raise UserError("Please Enter the Date that is greater than the schedule date")
        if not self.duration:
            raise UserError("Please Enter a Valid Duration took for the completion of Work")

        # if self.maintenance_id:
        #     wrk_ords_ids = self.env['maintenance.work.order'].search(
        #         [('maintenance_id', '=', self.maintenance_id.id), ('id', '!=', self.id),
        #          ('state', 'in', ['draft', 'assigned', 'hold'])])
        #     if not wrk_ords_ids:
        #         self.maintenance_id.state = 'done'

        self.write({'state': 'done'})

    def action_view_mr(self):
        """
        :return:
        """
        mr_ids = self.env['requisition.line'].search([('workorder_id', '=', self.id)]).mapped('requisition_id').ids
        result = {
            "type": "ir.actions.act_window",
            "res_model": "material.purchase.requisition",
            "domain": [('id', 'in', mr_ids)],
            "context": {"create": False},
            "name": _("Material Requisition"),
            'view_mode': 'tree,form',
        }
        return result

    def cancel(self):
        """
        Function to cancel the work order
        :return:
        """

        self.write({'state': 'rejected'})


class WorkOrderLine(models.Model):
    _name = "work.order.line"

    workorder_id = fields.Many2one('maintenance.work.order', string='Work Order')
    product_id = fields.Many2one('product.product', string="Product")
    description = fields.Text(string="Description", required=True)
    qty = fields.Float(string="Qty", default=1.0, required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit Of Measure")
    vendor_id = fields.Many2one('res.partner', string="Vendors", domain=[('supplier_rank', '>', 0)])
    currency_id = fields.Many2one('res.currency', string='Currency')
    price_unit = fields.Monetary("Unit Price")
    requisition_line_id = fields.Many2one('requisition.line')

    @api.onchange('product_id')
    def onchange_product_id(self):
        if self.product_id:
            self.uom_id = self.product_id.uom_id.id
            self.description = self.product_id.name
