import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class RealizedGainReport(models.TransientModel):
    _name = 'realized.gain.report'
    _description = 'Realized Exchange Gain Loss Report'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_realized_gain_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Realized Exchange Gain Loss Report')

        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right','font_size': 10, 'num_format': '0.00' })

        worksheet.merge_range('A2:F2', 'Realized Exchange Gain Loss Report', title_format)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.write_row('A4:F4', [''] * 14)
        worksheet.set_row(1, 30)
        worksheet.set_row(4, 20)

        column_widths = [15, 20, 20, 20, 22, 20,15,15,20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Journal', 'Bill/Invoice Number', 'Odoo Reference #',
                   'GL Date','Party Name','Currency',
                   'Amount', 'Exchange Rate', 'Realized (Gain)/Loss']

        worksheet.write_row('A5', headers, header_format)

        domain = []
        domain.append(('move_type', '=', ['out_invoice', 'in_invoice']))
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.company_id:
            domain.append(('company_id', 'in', self.company_id.ids))


        invoices_lines = self.env['account.move.line'].search(domain)


        row = 5
        for line in invoices_lines:
            worksheet.write(row, 0, line.move_id.journal_id.name or '', data_format)
            worksheet.write(row, 1, line.move_name or '', data_format)
            # worksheet.write(row, 2, str(line.date) or '', data_format)
            worksheet.write(row, 3, str(line.date) or '', data_format)
            worksheet.write(row, 5, line.currency_id.name or '', data_format)
            # debit = line.debit if line.debit is not None else 0
            # credit = line.credit if line.credit is not None else 0
            # worksheet.write(row, 6, debit - credit or '', data_format)
            worksheet.write(row, 6, line.amount_currency or '0.00', num_data_format)
            worksheet.write(row, 7, line.exchange_rate or '0.00', num_data_format)
        #     worksheet.write(row, 8, line.partner_id.base_currency_id.name or '', data_format)
            row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Realized Exchange Gain Loss Report.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'realized.gain.report',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }