import base64
import xlsxwriter
from odoo import models, api
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class VendorBalanceSummary(models.TransientModel):
    _name = 'vendor.balance.summary'
    _description = 'Vendor Balance Summary Report Wizard'

    is_as_on_date = fields.Boolean(string="As On Date", default=False)
    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", required=True, default=fields.Date.context_today)
    company_id = fields.Many2many('res.company', string="Company", default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_vendor_balance_xls(self):
        print("action_download_vendor_balance_xls")
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Vendor Balance Summary')

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'left', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right', 'font_size': 10, 'num_format': '0.00' })

        worksheet.merge_range('A1:F1', 'Vendor Balance Summary', title_format)

        if self.is_as_on_date:
            date_range_str = f'As On Date: {self.date_to}' if self.date_to else ''
        else:
            date_range_str = f'Date Range: {self.date_from} to {self.date_to}' if self.date_from and self.date_to else ''

        worksheet.merge_range('A2:F2', '')
        # Formatting for the date range
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.merge_range('A4:F4', '')
        worksheet.set_row(0, 30)
        worksheet.set_row(4, 20)

        column_widths = [15, 25, 20, 20, 22, 20, 15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Retailer Code', 'Retailer Name', 'Retailer Type',
                   'Amount [Entity Currency]', 'Foreign Amount', 'Base Currency']

        worksheet.write_row('A5', headers, header_format)

        domain = []
        if self.date_from and self.is_as_on_date == False:
            domain.append(('date', '>=', self.date_from))
        if self.date_to:
            domain.append(('date', '<=', self.date_to))
        if self.company_id:
            domain.append(('company_id', 'in', self.company_id.ids))
        domain.append(('move_type', '=', 'entry'))
        domain.append(('reconciled', '!=', True))

        print("domain", domain)

        invoices_lines = self.env['account.move.line'].search(domain)
        # invoices_lines = self.env['account.move.line'].search([
        # ('move_type','=', 'entry'),('reconciled', '!=', True),
        # ('company_id', 'in',self.env.company.ids)])
        partners = invoices_lines.mapped('partner_id')
        filtered_partners = [partner for partner in partners if partner.supplier_rank >= 1]
        print("partners", partners)
        row = 5
        for partner in filtered_partners:
            print("partner", partner.name)
            summary_data = invoices_lines.filtered(lambda l: l.partner_id == partner)
            foreign_amount = sum(summary_data.mapped('amount_currency'))
            vendor_balance = sum(summary_data.mapped('balance'))
            worksheet.write(row, 0, partner.contact_code or '', data_format)
            worksheet.write(row, 1, partner.name or '', data_format)
            customer_type = dict(partner._fields['customer_type'].selection).get(partner.customer_type, '')
            worksheet.write(row, 2, customer_type or '', data_format)
            worksheet.write(row, 3, abs(vendor_balance) or '0.00', num_data_format)
            worksheet.write(row, 4, abs(foreign_amount) or '0.00', num_data_format)
            worksheet.write(row, 5, partner.base_currency_id.name or '', data_format)
            row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Vendor Balance Summary.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'vendor.balance.summary',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
