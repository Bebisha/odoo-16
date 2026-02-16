from odoo import fields, models, _


class KGSelectServiceWizard(models.TransientModel):
    _name = "service.select.wizard"
    _description = "Service based display report"

    name = fields.Char(string="Name")
    service_ids = fields.Many2many("crm.service", string="Service", required=True)

    def print_pipeline_report(self):
        return {
            'name': _('Service Wise Pipeline'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.lead',
            'view_mode': 'graph,pivot,cohort,tree,form',
            'target': 'current',
            'domain': [('service', 'in', self.service_ids.ids)],
        }
