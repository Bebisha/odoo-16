import base64
import xlsxwriter
from odoo import models, api
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class CustomerBalanceSummary(models.TransientModel):
    _name = 'customer.balance.summary'
    _description = 'Customer Balance Summary Report Wizard'

    is_as_on_date = fields.Boolean(string="As On Date",default=False)
    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_customer_balance_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Customer Balance Summary')

        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A2:F2', 'Customer Balance Summary', title_format)

        if self.is_as_on_date:
            date_range_str = f'As On Date: {self.date_to}' if self.date_to else ''
        else:
            date_range_str = f'Date Range: {self.date_from} to {self.date_to}' if self.date_to else ''

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.write_row('A4:F4', [''] * 14)

        column_widths = [15, 25, 20, 20, 22, 20, 15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Corporate id', 'Customer Name', 'Customer Type',
                   'Amount [Entity Currency]', 'Foreign Amount', 'Base Currency']
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right', 'valign': 'right', 'font_size': 10, 'num_format': '0.00' })

        worksheet.write_row('A5', headers, header_format)
        worksheet.set_row(1, 30)
        worksheet.set_row(4, 20)


        invoices_lines = self.env['account.move.line'].search([
            # ('move_type', '=', 'entry'),
            ('move_id.state','=','posted'),
            ('reconciled', '=', False),
            ('company_id', 'in', self.env.company.ids)])
        print("invoices_lines",invoices_lines)
        mapped_invoices_lines = invoices_lines.mapped('partner_id')
        print("mapped_invoices_lines",mapped_invoices_lines)
        row = 5
        for partner in mapped_invoices_lines:
            if partner.customer_rank >= 1:
                summary_line = invoices_lines.filtered(lambda l: l.partner_id == partner)

                partner_balance = sum(summary_line.mapped('balance'))
                foreign_amount = sum(summary_line.mapped('amount_currency'))

                worksheet.write(row, 0, partner.contact_code or '', data_format)
                worksheet.write(row, 1, partner.name or '', data_format)
                customer_type = dict(partner._fields['customer_type'].selection).get(partner.customer_type, '')
                worksheet.write(row, 2, customer_type or '', data_format)
                worksheet.write(row, 3, partner_balance or 0.00, num_data_format)
                worksheet.write(row, 4, foreign_amount or 0.00, num_data_format)
                worksheet.write(row, 5, partner.base_currency_id.name or '', data_format)
                row += 1



        # for line in invoices_lines:
        #     if line.partner_id.customer_rank >= 1:
        #         worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
        #         worksheet.write(row, 1, line.partner_id.name or '', data_format)
        #         customer_type = dict(line.partner_id._fields['customer_type'].selection).get(line.partner_id.customer_type, '')
        #         worksheet.write(row, 2, customer_type or '', data_format)
        #         # worksheet.write(row, 2, line.move_name or '', data_format)
        #         debit = line.debit if line.debit is not None else 0
        #         credit = line.credit if line.credit is not None else 0
        #         worksheet.write(row, 3, debit - credit or '', data_format)
        #         worksheet.write(row, 4, line.amount_currency or '0.0', data_format)
        #         worksheet.write(row, 5, line.partner_id.base_currency_id.name or '', data_format)
        #     row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Customer Balance Summary.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'customer.balance.summary',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }