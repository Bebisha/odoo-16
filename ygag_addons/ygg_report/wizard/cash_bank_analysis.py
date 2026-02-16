import base64
from io import BytesIO
import xlsxwriter
from dateutil.relativedelta import relativedelta
from odoo import models, fields,api
from odoo.exceptions import ValidationError


class CashBankAnalysis(models.TransientModel):
    _name = 'cash.bank.analysis'
    _description = 'Cash and Bank Analysis'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    account_id = fields.Many2many('account.account',string="GL Account")

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_cash_analysis_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Cash and Bank Analysis')

        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'center', 'valign': 'left', 'font_size': 10})
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'left', 'valign': 'vcenter'})
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'left', 'valign': 'vcenter'})
        data_format = workbook.add_format({'align': 'left', 'valign': 'left', 'font_size': 10})
        num_data_format = workbook.add_format({'align': 'right', 'valign': 'right', 'font_size': 10, 'num_format': '0.00'})

        worksheet.merge_range('A2:C2', 'Cash and Bank Analysis', title_format)
        worksheet.set_row(1, 30)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:C3', date_range_str, date_range_format)


        column_widths = [15, 25, 20,15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = []
        customer_headers = ['Corporate ID', 'Corporate Company Name', 'Prepaid/Postpaid', ]
        vendor_header = ['Vendor Code', 'Vendor Name', 'Prepaid/Postpaid']
        current_date = self.date_from
        months = []
        new_domain = []
        if self.account_id:
            new_domain.append(('account_id', 'in', self.account_id.ids))
        new_domain.append(('move_id.state', '=', 'posted'))
        invoices_lines_new = self.env['account.move.line'].search(new_domain)

        if not self.date_from:
            find_date = invoices_lines_new.mapped('date')
            if find_date:
                current_date = min(find_date)

        while current_date <= self.date_to:
            month_str = current_date.strftime('%b %Y')
            headers.append(month_str)
            months.append(current_date)
            current_date = (current_date.replace(day=1) + relativedelta(months=1)).replace(day=1)


        if self.date_from:
            opening_balance_lines = invoices_lines_new.filtered(lambda c: c.date < self.date_from)
        else:
            opening_balance_lines = invoices_lines_new
        opening_balance = sum(line.balance for line in opening_balance_lines)

        worksheet.write_row(4, 4, headers, header_format)
        worksheet.write_row(7, 0, customer_headers, header_format)
        worksheet.write('D6', f'Opening: {opening_balance}' , data_format)



        domain = []
        if self.date_from:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.account_id:
            domain.append(('account_id', 'in', self.account_id.ids))
        domain.append(('move_id.state', '=', 'posted'))

        invoices_lines = self.env['account.move.line'].search(domain)

        partner_totals = {}

        for line in invoices_lines:
            partner = line.partner_id
            line_month = line.date.replace(day=1)
            amount = line.debit - line.credit

            if partner not in partner_totals:
                partner_totals[partner] = {month: 0 for month in months}

            if line_month in partner_totals[partner]:
                partner_totals[partner][line_month] += amount

        row = 8
        invoices_line_pat = invoices_lines.mapped('partner_id')

        for partner in invoices_line_pat:
            print("partner.customer_rank", partner.customer_rank)
            if partner.customer_rank >= 1:

                partner_lines = invoices_lines.filtered(lambda line: line.partner_id == partner)

                worksheet.write(row, 0, partner.contact_code or '', data_format)
                worksheet.write(row, 1, partner.name or '', data_format)
                customer_type = dict(partner._fields['customer_type'].selection).get(partner.customer_type, '')
                worksheet.write(row, 2, customer_type or '', data_format)

                month_totals = {month: 0 for month in months}
                for line in partner_lines:
                    line_month = line.date.replace(day=1)
                    if line_month in month_totals:
                        month_totals[line_month] += line.debit - line.credit

                for col, month in enumerate(months, start=4):
                    worksheet.write(row, col, month_totals[month], data_format)

                row += 1

        worksheet.write(f'D{row + 1}', 'Total', data_format)

        vendor_start_row = row + 2
        worksheet.write_row(vendor_start_row, 0, vendor_header, header_format)

        vendor_row = vendor_start_row + 1
        invoices_line_pat = invoices_lines.mapped('partner_id')

        for partner in invoices_line_pat:
            print("partner.supplier_rank", partner.supplier_rank)
            if partner.supplier_rank >=1:

                partner_lines = invoices_lines.filtered(lambda line: line.partner_id == partner)

                worksheet.write(vendor_row, 0, partner.contact_code or '', data_format)
                worksheet.write(vendor_row, 1, partner.name or '', data_format)
                customer_type = dict(partner._fields['customer_type'].selection).get(partner.customer_type, '')
                worksheet.write(vendor_row, 2, customer_type or '', data_format)

                month_totals = {month: 0 for month in months}
                for line in partner_lines:
                    line_month = line.date.replace(day=1)
                    if line_month in month_totals:
                        month_totals[line_month] += line.debit - line.credit

                for col, month in enumerate(months, start=4):
                    worksheet.write(vendor_row, col, month_totals[month], num_data_format)

                vendor_row += 1

        worksheet.write(f'D{vendor_row + 1}', f'Closing:{opening_balance}', num_data_format)
        worksheet.write(f'D{vendor_row + 2}', 'Total', num_data_format)

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()
        #
        attachment = self.env['ir.attachment'].create({
            'name': f'Cash and Bank Analysis',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'cash.bank.analysis',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }