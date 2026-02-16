import base64
import xlsxwriter
from odoo import models, api
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class TopMerchantPurchase(models.TransientModel):
    _name = 'top.merchant.purchase'
    _description = ' Top Merchant Purchase Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_top_purchase_xls(self):
        print("YYYYYYYYYYYYYYYYy")
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Top 25 Merchants By Purchases')

        company_str = f'Company Name: {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format(
            {'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:F1', company_str, company_str_format)

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'valign': 'left', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left','font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right','font_size': 10, 'num_format': '0.00' })

        worksheet.merge_range('A2:F2', 'Top 25 Merchants By Purchases', title_format)
        date_range_str = f'Date Range: {self.date_from} to {self.date_to}' if self.date_from and self.date_to else 'Invoice Date Range: Not specified'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.write_row('A4', [''] * 14)
        worksheet.set_row(1, 30)

        column_widths = [15, 25, 20, 20, 20, 22,]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Retailer Code', 'Retailer Name', 'Company',
                   'Foreign Currency', 'Amount AED', 'Amount Foreign Currency']

        worksheet.write_row('A5', headers, header_format)

        domain = []
        if self.date_from:
            domain.append(('request_date', '>=', self.date_from))
        if self.date_to:
            domain.append(('request_date', '<=', self.date_to))
        if self.company_id:
            domain.append(('company_id', 'in', self.company_id.ids))
        print("domain", domain)
        vendor_dict = {}
        purchase_order_ids = self.env['ygg.purchase.request'].search(domain)  # Apply the domain filter
        print("purchase_order_ids", purchase_order_ids)
        if purchase_order_ids:
            for order in purchase_order_ids:
                if order.partner_id not in vendor_dict:
                    vendor_dict[order.partner_id] = 0
                vendor_dict[order.partner_id] += order.amount_total

            # Sort customers by total amount in descending order
        sorted_vendor = sorted(
            vendor_dict.items(), key=lambda x: x[1], reverse=True
        )

        # Take the top 25 customers
        top_vendor = sorted_vendor[:25]

        row = 5
        for vendor,amount in top_vendor:
            print("purchase",vendor)
            worksheet.write(row, 0, vendor.contact_code or '', data_format)
            worksheet.write(row, 1, vendor.name or '', data_format)
            worksheet.write(row, 2, vendor.company_id.name or '', data_format)
            # debit = line.debit if line.debit is not None else 0
            # credit = line.credit if line.credit is not None else 0
            worksheet.write(row, 3, vendor.currency_id.name or '', data_format)
            worksheet.write(row, 4, amount or '0.00', num_data_format)
            # worksheet.write(row, 5, purchase.partner_id.base_currency_id.name or '', data_format)
            row += 1
        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Top 25 Merchants By Purchases.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'top.merchant.payment',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
