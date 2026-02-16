import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class PaidCustomerWizard(models.TransientModel):
    _name = 'paid.customer.wizard'
    _description = 'Paid Customer Invoice Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_proforma_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Paid Customer Invoices')

        company_str = f' {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:G1', company_str, company_str_format)

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'valign': 'vcenter', 'font_size': 10,'text_wrap': True})
        data_format = workbook.add_format({'align': 'center', 'valign': 'left', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'center', 'valign': 'right', 'font_size': 10, 'num_format': '0.00' })
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A2:G2', 'Paid Customer Invoices', title_format)
        worksheet.set_row(1, 30)
        worksheet.set_row(3, 25)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:G3', date_range_str, date_range_format)

        worksheet.write_row('A4', [''] * 14)

        column_widths = [10, 15, 15, 15, 20, 15, 20, 20, 30, 20, 15,20, 25, 25, 20, 20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Corporate id', 'Customer', 'Proforma Invoice number', 'Odoo Invoice #', 'Invoice Date',
                   'Invoice Due Date', 'Payment Date', 'Odoo Payment #', 'Label', 'Memo', 'Journal',
                   'Foreign Currency', 'Amount [Entity Currency]', 'Amount Local Currency','Bank Name',]

        worksheet.write_row('A4', headers, header_format)

        domain = []
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        # domain.append(('move_type', '=', 'entry'))
        # domain.append(('move_type', '=', 'out_invoice'))

        invoices = self.env['account.move'].search(domain)

        paid_invoices = invoices.filtered(lambda inv: inv.ygg_payment_state == 'paid')


        row = 4

        for invoice in invoices:
            for line in invoice.invoice_line_ids:
                # if line.partner_id.customer_rank >= 1:
                worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
                worksheet.write(row, 1, line.partner_id.name or '', data_format)
                worksheet.write(row, 2, invoice.ref or '', data_format)
                worksheet.write(row, 3, invoice.name or '', data_format)
                if invoice.invoice_date:
                    worksheet.write(row, 4, str(invoice.invoice_date) or '', data_format)
                if invoice.invoice_date_due:
                    worksheet.write(row, 5, str(invoice.invoice_date_due) or '', data_format)
                if invoice.date:
                    worksheet.write(row, 6, str(invoice.date) or '', data_format)
                worksheet.write(row, 7, invoice.payment_reference or '', data_format)
                worksheet.write(row, 8, line.name or '', data_format)
                worksheet.write(row, 9, invoice.name or '', data_format)
                worksheet.write(row, 10, invoice.journal_id.name or '', data_format)
                entity_total = invoice.currency_id._convert(invoice.amount_total_signed, self.env.company.currency_id, self.env.company, invoice.date)
                worksheet.write(row, 11, line.amount_currency or '0.00', num_data_format)
                worksheet.write(row, 12, entity_total or 0.00, num_data_format)
                worksheet.write(row, 13, invoice.amount_total_signed or 0.00, num_data_format)
                worksheet.write(row, 14, invoice.partner_bank_id.bank_id.name or '', data_format)
                row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Paid Customer Invoice.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'paid.customer.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }