import base64
import xlsxwriter
from odoo import models, api
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class UnrealizedGainReport(models.TransientModel):
    _name = 'unrealized.gain.report'
    _description = 'Unrealized Exchange Gain Loss Report'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_unrealized_gain_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Unrealized Exchange Gain Loss Report')

        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left',  'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right',  'font_size': 10, 'num_format': '0.00' })

        worksheet.merge_range('A2:F2', 'Unrealized Exchange Gain Loss Report', title_format)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)
            # Formatting for the date range

        worksheet.write_row('A4:F4', [''] * 14)

        column_widths = [15, 25, 20, 20, 22, 20, 15,20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['GL Account', 'GL Description', 'Currency','Amount in Local Currency',
                   'Amount [Entity Currency]', 'FX rate', 'Unrealized (Gain)/Loss']


        worksheet.write_row('A5', headers, header_format)
        worksheet.set_row(1,30)
        worksheet.set_row(4,20)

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
            worksheet.write(row, 0, line.account_id.name or '', data_format)
            worksheet.write(row, 1, line.move_name or '', data_format)
            worksheet.write(row, 2, line.currency_id.name or '', data_format)
            worksheet.write(row, 3, line.amount_currency or '0.00', num_data_format)
            debit = line.debit if line.debit is not None else 0
            credit = line.credit if line.credit is not None else 0
            worksheet.write(row, 4, debit - credit or '0.00', num_data_format)
            forex_rate_value = dict(line.move_id._fields['forex_rate'].selection).get(line.move_id.forex_rate)
            worksheet.write(row, 5, forex_rate_value or '', data_format)

            row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Unrealized Gain Loss Report.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'unrealized.gain.report',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }