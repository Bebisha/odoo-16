import base64
from io import BytesIO
import io
import xlsxwriter
from dateutil.relativedelta import relativedelta
from odoo import models, api
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class GLAccountsAnalysis(models.TransientModel):
    _name = 'gl.analysis.report'
    _description = 'GL Analysis Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today, required=True)
    account_id = fields.Many2many('account.account',string="GL Account")

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_gl_analysis_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('GL Accounts Analysis')

        header_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'left', 'font_size': 10})
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        data_format = workbook.add_format({'align': 'left','font_size': 10})
        num_data_format = workbook.add_format({'align': 'right', 'font_size': 10, 'num_format': '0.00'})
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})


        worksheet.merge_range('A1:F1', 'GL Accounts Analysis', title_format)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        column_widths = [15, 25, 20, 25, 20]  # Adjust as needed
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Corporate ID', 'Corporate Company Name', 'Vendor Code', 'Vendor Name', 'GL Accounts']
        current_date = self.date_from
        months = []

        # Domain Filters
        domain = []
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.account_id:
            domain.append(('account_id', 'in', self.account_id.ids))
        domain.append(('move_id.state', '=', 'posted'))

        invoices_lines = self.env['account.move.line'].search(domain)
        row = 4

        if not self.date_from:
            find_date = invoices_lines.mapped('date')
            if find_date:
                current_date = min(find_date)


        while current_date <= self.date_to:
            month_str = current_date.strftime('%b %Y')
            headers.append(month_str)
            months.append(current_date)
            current_date = (current_date.replace(day=1) + relativedelta(months=1)).replace(day=1)

        worksheet.write_row(3, 0, headers, header_format)

        mapped_account = invoices_lines.mapped('account_id')
        for account in mapped_account:
            account_lines = invoices_lines.filtered(lambda l:l.account_id == account)
            for line in account_lines:
                worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
                worksheet.write(row, 1, line.company_id.name or '', data_format)
                worksheet.write(row, 2, line.move_name or '', data_format)
                worksheet.write(row, 3, line.partner_id.name or '', data_format)
                worksheet.write(row, 4, line.account_id.name or '', data_format)

                for col, month in enumerate(months, start=5):
                    start_of_month = month
                    end_of_month = (month + relativedelta(months=1)) - relativedelta(days=1)

                    # Check if the line's date falls within the current month's range
                    if start_of_month <= line.date <= end_of_month:
                        worksheet.write(row, col, line.debit - line.credit, num_data_format)

                row += 1

        # for line in invoices_lines:
        #     worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
        #     worksheet.write(row, 1, line.company_id.name or '', data_format)
        #     worksheet.write(row, 2, line.move_name or '', data_format)
        #     worksheet.write(row, 3, line.partner_id.name or '', data_format)
        #     worksheet.write(row, 4, line.account_id.name or '', data_format)
        #
        #
        #     for col, month in enumerate(months, start=5):
        #         start_of_month = month
        #         end_of_month = (month + relativedelta(months=1)) - relativedelta(days=1)
        #
        #         # Check if the line's date falls within the current month's range
        #         if start_of_month <= line.date <= end_of_month:
        #             worksheet.write(row, col, line.debit - line.credit, num_data_format)
        #
        #     row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'GL Accounts Analysis',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'gl.analysis.report',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
