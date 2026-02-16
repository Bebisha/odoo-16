from odoo import models, fields


class WorkOrderWizard(models.TransientModel):
    _name = 'work.order.wizard'
    _description = 'Work Order Wizard'

    note = fields.Text(string="Description", required=True)
    technician = fields.Many2one('res.partner', 'Technician', required=True)

    maintenance_id = fields.Many2one('property.maintenance', string='Maintenance')

    def confirm(self):
        """Create work order """

        if 'assign_reviewer' in self._context and self._context.get('assign_reviewer'):
            self.maintenance_id.write({
                'state': 'review',
                'assigned_date': fields.Datetime.now(),
                'technician_id': self.technician})
        else:
            if self.maintenance_id:
                work_order = self.env['maintenance.work.order'].sudo().create({
                    # 'name': self.env['ir.sequence'].next_by_code('maintenance.work.order') or 'New',
                    'maintenance_id': self.maintenance_id.id,
                    'user_id': self.env.uid,
                    'description': self.note,
                    'technician': self.technician.id,
                    'company_id': self.maintenance_id.company_id.id,
                })
                self.maintenance_id.state = 'work_order'
