import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class JournalReportWizard(models.TransientModel):
    _name = 'journal.report.wizard'
    _description = 'Journal Entries Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_journal_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Journal Entries')

        company_str = f'Company Name: {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format(
            {'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A2:F2', company_str, company_str_format)
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'left', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'left', 'valign': 'vcenter','font_size': 10,'text_wrap': True})
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        data_format = workbook.add_format({'align': 'left', 'valign': 'vcenter','font_size': 10,})
        num_data_format = workbook.add_format({'align': 'right', 'num_format': '0.00','font_size': 10,})
        worksheet.merge_range('A3:F3', 'Journal Entries', title_format)
        worksheet.set_row(2, 30)

        date_range_str = f'Date Range: {self.date_from} to {self.date_to}' if self.date_from and self.date_to else ''
        worksheet.merge_range('A4:F4', date_range_str, date_range_format)

        # worksheet.write_row('A4', [''] * 14)

        column_widths = [15, 15, 20, 20, 20, 25, 20, 20, 30, 20, 15, 20, 20, 20, 20, 20,20,25]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['GL Date', 'Invoice number', 'Odoo Reference #', 'Customer/Vendor Name id', 'Customer/Vendor Name',
                   'Label', 'Memo', 'Journal', 'GL Account #', 'GL Account Name', 'Foreign Currency',
                   'Debit Amount [Entity Currency]', 'Credit Amount [Entity Currency]', 'Foreign Currency Debit Amount', 'Foreign Currency Credit Amount','Created By','Posting Status' ]

        worksheet.write_row('A5', headers, header_format)
        worksheet.set_row(4, 30)

        domain = []
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))

        domain.append(('company_id', 'in', self.env.company.ids))
        domain.append(('move_type', '=', 'entry'))
        domain.append( ('move_id.state','=','posted'))

        print("domain", domain)

        invoices = self.env['account.move.line'].search(domain)

        print("invoices",len(invoices))
        row = 5

        for invoice in invoices:
                worksheet.write(row, 0, str(invoice.date)or '', data_format)
                worksheet.write(row, 1, invoice.move_name or '', data_format)
                # worksheet.write(row, 2, invoice.partner_id.id or '', data_format)
                worksheet.write(row, 3, invoice.partner_id.id or '', data_format)
                worksheet.write(row, 4, invoice.partner_id.name or '', data_format)
                worksheet.write(row, 5, invoice.name or '', data_format)
                worksheet.write(row, 6, invoice.move_name or '', data_format)
                worksheet.write(row, 7, invoice.journal_id.name or '', data_format)
                worksheet.write(row, 8, invoice.account_id.code  or '', data_format)
                worksheet.write(row, 9, invoice.account_id.name or '', data_format)
                worksheet.write(row, 10, abs(invoice.amount_currency) or '0.00', num_data_format)
                worksheet.write(row, 11, invoice.debit or '0.00', num_data_format)
                worksheet.write(row, 12, invoice.credit or '0.00', num_data_format)
                if invoice.amount_currency > 0:
                    worksheet.write(row, 13, invoice.amount_currency or '0.00',
                                    num_data_format)
                    worksheet.write(row, 14, '0.00', num_data_format)
                elif invoice.amount_currency < 0:
                    worksheet.write(row, 14, abs(invoice.amount_currency) or '0.00',
                                    num_data_format)
                    worksheet.write(row, 13, '0.00', num_data_format)
                else:
                    worksheet.write(row, 13, '0.00', num_data_format)
                    worksheet.write(row, 14, '0.00', num_data_format)
            #     entity_total = invoice.currency_id._convert(invoice.amount_total_signed, self.env.company.currency_id,
            #                                                 self.env.company, invoice.date)
            #     print("entity_total", entity_total)
            #     # worksheet.write(row, 11, line.exchange_rate or '')
            #     worksheet.write(row, 12, entity_total or 0.0)
            #     worksheet.write(row, 13, invoice.amount_total_signed or 0.0)
            #     worksheet.write(row, 14, invoice.partner_bank_id or '', data_format)
                worksheet.write(row, 15, invoice.create_uid.name or '', data_format)
                state_value = dict(invoice.move_id._fields['state'].selection).get(invoice.move_id.state)
                worksheet.write(row, 16, state_value or '', data_format)

                row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Journal Entries.xlsx',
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