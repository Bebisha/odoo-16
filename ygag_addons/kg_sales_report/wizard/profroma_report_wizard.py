import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class ProformaReportWizard(models.TransientModel):
    _name = 'proforma.report.wizard'
    _description = 'Proforma Invoice Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date",default=fields.Date.context_today)

    @api.onchange('date_from','date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_proforma_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Proforma Invoices')

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'text_wrap': True, 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right', 'num_format': '0.00', 'font_size': 10, })
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})

        worksheet.merge_range('A1:G1', 'List of Proforma Invoices', title_format)
        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:G3', date_range_str, date_range_format)

        worksheet.write_row('A3', [''] * 14)

        column_widths = [20, 15, 35, 15, 20, 15, 20, 20, 30, 20, 15, 15, 15, 20, 20, 20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Invoice Number', 'Corporate id', 'Corporate Company Name', 'Base Currency', 'PO Number',
                   'Invoice Date', 'Reference', 'Product', 'Description', 'Brand Currency', 'Quantity',
                   'Forex Rate', 'Price/Unit', 'Service charge', 'Tax', 'Subtotal']

        worksheet.write_row('A4', headers, header_format)

        invoices = self.env['ygg.proforma.invoice'].search([
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to)
        ])

        row = 4
        for invoice in invoices:
            for line in invoice.proforma_line_ids:
                worksheet.write(row, 0, invoice.name or '',data_format)
                worksheet.write(row, 1, invoice.partner_id.id or '',data_format)
                worksheet.write(row, 2, invoice.partner_id.name or '',data_format)
                worksheet.write(row, 3, invoice.currency_id.name or '',data_format)
                worksheet.write(row, 4, invoice.po_number or '',data_format)
                worksheet.write(row, 5, str(invoice.date) or '',data_format)
                worksheet.write(row, 6, invoice.name or '',data_format)
                worksheet.write(row, 7, line.product_id.product_code or '',data_format)
                worksheet.write(row, 8, line.name or '',data_format)
                worksheet.write(row, 9, line.currency_id.name or '',data_format)
                worksheet.write(row, 10, line.qty or 0,data_format)
                worksheet.write(row, 11, line.exchange_rate or '')
                worksheet.write(row, 12, line.price_unit or 0.00,num_data_format)
                worksheet.write(row, 13, line.service_charge or 0.00,num_data_format)
                # vat_amount = 0.0
                # if line.tax_id:
                #     untaxed_amount = line.qty * line.price_unit
                #     vat_amount += (untaxed_amount * line.tax_id.amount) / 100
                # worksheet.write(row, 14, vat_amount or 0.0)
                tax_amount = 0.0
                if line.tax_id:
                    taxes = line.tax_id.compute_all(
                        line.price_unit,
                        currency=line.currency_id,
                        quantity=line.qty,
                        product=line.product_id,
                    )
                    tax_amount = sum(t['amount'] for t in taxes['taxes'])
                worksheet.write(row, 14, tax_amount or 0.0)
                # worksheet.write(row, 14, line.tax_id.amount or 0.0)
                worksheet.write(row, 15, line.sub_total or 0.0)
                row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Proforma_Invoices.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'proforma.report.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }


