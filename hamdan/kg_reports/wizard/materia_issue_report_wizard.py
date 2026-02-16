from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class StockPicking(models.TransientModel):
    _name = 'material_issue.report.wizard'

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    unit_id = fields.Many2one('property.unit', string="Unit")

    @api.onchange('start_date', 'end_date')
    def _onchange_check_date(self):
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError(_('End date cannot be greater than start date.'))

    def generate_materia_issue_report(self):
        report_vals = []
        domain = [('requisition_picking_id', '!=', False), ('company_id', '=', self.env.company.id)]
        if self.unit_id:
            domain.append(('unit_id', '=', self.unit_id.id))
        if self.start_date:
            domain.append(('scheduled_date', '>=', self.start_date))
        if self.end_date:
            domain.append(('scheduled_date', '<=', self.end_date))

        material_issues = self.env['stock.picking'].search(domain)
        for issues in material_issues:
            for product in issues.move_ids:
                val = {
                    'issue_no': issues.name,
                    'issue_date': issues.scheduled_date,
                    'product': product.name,
                    'flat': issues.unit_id.name,
                    'building': issues.unit_id.unit_cat_id.name,
                    'mr': issues.requisition_picking_id.display_name,
                    'rate': product.product_id.standard_price,
                    'qty': product.product_uom_qty,
                    'value': product.product_id.standard_price * product.product_uom_qty
                }
                report_vals.append(val)

        data = {
            'form': self.read()[0],
            'report_vals': report_vals
        }
        return self.env.ref('kg_reports.action_material_issue_report').report_action(None, data=data)
