from odoo import fields, models, _, api


class InvoiceAnalysis(models.TransientModel):
    _name = 'crm.invoice.analysis.report'

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    user_ids = fields.Many2many('res.users', string='Salesperson')

    def view_invoice(self):
        domain = []
        if self.start_date:
            domain.append(('inv_date', '>=', self.start_date))
        if self.end_date:
            domain.append(('inv_date', '<=', self.end_date))
        if self.user_ids:
            domain.append(('salesperson_id', 'in', self.user_ids.ids))
        line = self.env['invoice.detail.line'].search(domain)

        return {
            'name': _('Invoice  Details'),
            'type': 'ir.actions.act_window',
            'res_model': 'invoice.detail.line',
            'view_mode': 'tree',
            'target': 'current',
            'context': "{'create': False}",
            'domain': [('id', 'in', line.ids)]

        }
