import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class PaidVendorWizard(models.TransientModel):
    _name = 'paid.vendor.wizard'
    _description = 'Paid Customer Vendor Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_vendor_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Paid Vendor Invoices')

        company_str = f' {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:F1', company_str, company_str_format)

        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A2:F2', 'Paid Vendor Invoices', title_format)

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.write_row('A4', [''] * 14)

        column_widths = [15, 15, 15, 15, 20, 15, 20, 20, 30, 20, 15,20, 25, 25, 20, 20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Retailer Code', 'Retailer Name', 'Invoice number', 'Odoo Bill #', 'Bill Date',
                   'Bill Due Date', 'Payment Date', 'Odoo Bill Payment #', 'Label', 'Memo', 'Journal',
                   'Amount [Entity Currency]', 'Amount Local Currency', 'Foreign Currency','Bank Name',]
        header_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'left','font_size': 10})
        data_format = workbook.add_format({'align': 'left', 'font_size': 10,})
        num_data_format = workbook.add_format({'align': 'right' , 'num_format': '0.00','font_size': 10,})

        worksheet.write_row('A5', headers, header_format)

        invoices = self.env['account.move'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            # ('move_type', '=', 'in_invoice'),
        ])
        print("invoices",invoices.mapped('move_type'))
        # Filter out only the 'paid' invoices from the invoices list
        paid_invoices = invoices.filtered(lambda inv: inv.ygg_payment_state == 'paid')
        # Print the result
        print("Paid invoices:", paid_invoices.mapped('ygg_payment_state'))

        print("VVVVVVVV",self.env.company.name)

        row = 5

        # for invoice in paid_invoices:
        #     print("AAAAAAAAAAAA",invoice.name)
        #     print("BBBBBBBBBBB",invoice.customer_name)
        #     for line in invoice.invoice_line_ids:
        #         worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
        #         worksheet.write(row, 1, line.partner_id.name or '', data_format)
        #         worksheet.write(row, 2, invoice.name or '', data_format)
        #         # worksheet.write(row, 3, invoice.name or '', data_format)
        #         worksheet.write(row, 4, invoice.invoice_date or '', data_format)
        #         worksheet.write(row, 5, str(invoice.invoice_date_due) or '', data_format)
        #         # worksheet.write(row, 6, invoice.name or '', data_format)
        #         # worksheet.write(row, 7, line.product_id.product_code or '', data_format)
        #         worksheet.write(row, 8, line.name or '', data_format)
        #         # worksheet.write(row, 9, line.currency_id.name or '', data_format)
        #         worksheet.write(row, 10, invoice.journal_id.name or '', data_format)
        #         entity_total = invoice.currency_id._convert(invoice.amount_total_signed, self.env.company.currency_id, self.env.company, invoice.date)
        #         worksheet.write(row, 11, line.amount_currency or '0.0', data_format)
        #         worksheet.write(row, 12, entity_total or 0.0, data_format)
        #         worksheet.write(row, 13, invoice.amount_total_signed or 0.0, data_format)
        #         worksheet.write(row, 14, invoice.partner_bank_id.bank_id or '', data_format)
        #
        #     row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Paid Vendor Invoice.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'paid.vendor.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }