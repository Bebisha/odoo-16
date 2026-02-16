from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ExceptionReportWizard(models.TransientModel):
    _name = 'exception.report.wizard'

    start_date = fields.Date(string="Start Date", required=True)
    end_date = fields.Date(string="End Date", required=True)
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company")

    @api.constrains('start_date', 'end_date')
    def _check_date(self):
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError(_('End date cannot be greater than start date.'))

    def action_print_exception_report(self):
        exception_invoices = self.env['account.move'].search(
            [('state', '=', 'draft'), ('date', '<=', self.end_date), ('date', '>=', self.start_date),
             ('company_id', '=', self.company_id.id)])
        exception_list = []

        for invoice in exception_invoices:
            # state = dict(invoice._fields['state'].selection).get(invoice.state)
            exception_data = {
                'doc_type': dict(invoice._fields['move_type'].selection).get(invoice.move_type),
                "date": invoice.date,
                'name': invoice.name,
                'qty': sum(invoice.invoice_line_ids.mapped('quantity')),
                'status': dict(invoice._fields['state'].selection).get(invoice.state),
                'posted': "N",
                'amt_cr': sum(invoice.invoice_line_ids.mapped('credit')),
                'amt_db': sum(invoice.invoice_line_ids.mapped('debit')),
            }
            exception_list.append(exception_data)

        data = {
            'model_id': self.id,
            'to_date': self.start_date,
            'from_date': self.end_date,
            'exception': exception_list
        }
        return self.env.ref('kg_dunlop.action_generate_exception_pdf_report').report_action(None, data=data)
