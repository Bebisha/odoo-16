from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class CreateMaterialRequestWizard(models.TransientModel):
    _name = 'create_mr.wizard'

    work_orders_ids = fields.Many2many('maintenance.work.order', 'maintenance_work_order_rel', required=True,
                                       string="Work orders")
    complaints_id = fields.Many2one('property.maintenance')
    work_order_ids = fields.Many2many(related='complaints_id.material_request_ids')
    employee_id = fields.Many2one('hr.employee', required=True, string="Employee")
    department_id = fields.Many2one('hr.department', required=True, string="Department Responsible")
    mr_wizard_line_ids = fields.One2many('create_mr.wizard.line', 'mr_wizard_id', string="Requisitions Line")
    reason_for_requisition = fields.Text(string="Reason for requisition", required=True)

    def generate_material_request(self):
        # if self.work_orders_ids:
        #     for line in self.work_orders_ids.mapped('requisition_line_ids'):
        #         line.workorder_id.mr_created = True
        orderline = []
        for line in self.mr_wizard_line_ids:
            orderline.append((0, 0, {
                'work_order_line_id': line.requisition_id.id,
                'product_id': line.product_id.id,
                'description': line.description,
                'uom_id': line.product_id.uom_id.id,
                'qty': line.qty,
                'workorder_id': line.workorder_id.id,
                'maintenance_id': line.workorder_id.maintenance_id.id,
            }))
        if self.complaints_id.issue_against == 'property':
            issue_location = self.complaints_id.property_id.property_location.id
        else:
            issue_location = self.complaints_id.unit_id.unit_location.id
        requisition = self.env['material.purchase.requisition'].create({
            'employee_id': self.employee_id.id,
            'department_res_id': self.department_id.id,
            'company_id': self.env.company.id,
            'requisition_responsible_id': self.env.uid,
            'requisition_date': fields.Datetime.now(),
            'requisition_line_ids': orderline,
            'complaints_id': self.complaints_id.id,
            'reason_for_requisition': self.reason_for_requisition,
            'unit_id': self.complaints_id.unit_id.id if self.complaints_id.unit_id else False,
            'issue_against': self.complaints_id.issue_against,
            'issue_location': issue_location,
            'property_id': self.complaints_id.property_id.id if self.complaints_id.property_id else False,
            'project_id': self.complaints_id.property_id.project_id.id if self.complaints_id.property_id.project_id else False,
            # 'is_issue_location_readonly': True,
            # 'branch_id': self.complaints_id.branch_id.id,
        })
        if self.work_orders_ids:
            for wo in self.work_orders_ids:
                wo.mr_id = requisition.id
                for wo_line in wo.requisition_line_ids:
                    for req in requisition.requisition_line_ids:
                        if wo_line.id == req.work_order_line_id.id:
                            wo_line.requisition_line_id = req.id

    @api.onchange('work_orders_ids')
    def get_work_orders(self):
        if self.work_orders_ids:
            batch_lines = [(5, 0, 0)]
            for line in self.work_orders_ids.mapped('requisition_line_ids'):
                if line.workorder_id.mr_created == False:
                    batch_lines.append((0, 0, {"product_id": line.product_id.id,
                                               "description": line.description,
                                               "qty": line.qty,
                                               "uom_id": line.uom_id.id,
                                               "workorder_id": line.workorder_id.id,
                                               "requisition_id": line.id
                                               }))
                else:
                    raise ValidationError(
                        _('Already created a Material Request for this work order ( {} )'.format(
                            line.workorder_id.name)))

            self.write({'mr_wizard_line_ids': batch_lines})

        return {
            'domain': {
                'work_orders_ids': [
                    ('id', 'in', self.work_order_ids.ids), ('material_required', '=', True),
                    # ('state', '=', ('draft', 'assigned', 'hold'))
                ]
            }
        }


class CreateMaterialRequestWizardLine(models.TransientModel):
    _name = 'create_mr.wizard.line'

    mr_wizard_id = fields.Many2one('create_mr.wizard')
    product_id = fields.Many2one('product.product', string="Product", domain="[('type','not in',['service'])]")
    description = fields.Text(string="Description", required=True)
    qty = fields.Float(string="Qty", default=1.0, required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit Of Measure")
    workorder_id = fields.Many2one('maintenance.work.order', string='Work Order')
    mr_id = fields.Many2one('material.purchase.requisition', related='workorder_id.mr_id',
                            string="Material Requisition")
    requisition_id = fields.Many2one('work.order.line')

    # price_unit = fields.Monetary("Unit Price")
    # currency_id = fields.Many2one('res.currency', string='Currency', related='mr_wizard_id.currency_id.id')
