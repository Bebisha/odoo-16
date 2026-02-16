import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
import re
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class TopMerchantPayment(models.TransientModel):
    _name = 'top.merchant.payment'
    _description = 'Top 25 Merchants By Payments Report Wizard'

    date_from = fields.Date(string="Start Date")
    date_to = fields.Date(string="End Date", default=fields.Date.context_today)
    company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_top_payment_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Top 25 Merchants By Payments')

        company_str = f'Company Name: {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format(
            {'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:F1', company_str, company_str_format)

        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'center', 'valign': 'left', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'valign': 'left', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right', 'valign': 'vcenter', 'font_size': 10, 'num_format': '0.00' })

        worksheet.merge_range('A2:F2', 'Top 25 Merchants By Payments', title_format)

        date_range_str = f'Date Range: {self.date_from} to {self.date_to}' if self.date_from and self.date_to else 'Invoice Date Range: Not specified'
        worksheet.merge_range('A3:F3', date_range_str, date_range_format)

        worksheet.write_row('A4', [''] * 14)

        column_widths = [15, 15, 20, 25, 20, 25, 20]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Retailer Code', 'Retailer Name', 'Company',
                   'Foreign Currency', 'Amount AED', 'Amount Foreign Currency']

        worksheet.write_row('A5', headers, header_format)

        domain = []
        if self.date_from:
            domain.append(('created_on', '>=', self.date_from))
        if self.date_to:
            domain.append(('created_on', '<=', self.date_to))
        if self.company_id:
            domain.append(('company_id', 'in', self.company_id.ids))

        print("domain", domain)

        # merchant_dict = {}
        # merchant_payment = self.env['account.payment'].search(domain)
        # print("merchant_payment", merchant_payment)
        #
        # if merchant_payment:
        #     for mp in merchant_payment:
        #         if mp.customer_id not in merchant_dict:
        #             merchant_dict[mp.customer_id] = 0
        #         merchant_dict[mp.customer_id] += mp.amount
        #
        # # Sort customers by total amount in descending mp
        # sorted_merchant = sorted(
        #     merchant_dict.items(), key=lambda x: x[1], reverse=True
        # )
        #
        # # Take the top 25 customers
        # top_merchant = sorted_merchant[:25]
        #
        # # Format the top customers for display or export
        # # top_customer_list = [
        # #     {'customer_id': customer.id, 'amount': amount} for customer, amount in top_merchant
        # # ]
        # print("Top 25 Customers:", top_merchant)
        # row = 5
        #
        # for customer, amount in top_merchant:
        #     worksheet.write(row, 0, customer.contact_code or '', data_format)  # Parent Customer
        #     worksheet.write(row, 1, customer.name or '', data_format)  # Corporate ID
        #     worksheet.write(row, 2, customer.company_id.name or '', data_format)  # Company
        #     worksheet.write(row, 3, customer.currency_id.name or '', data_format)  # Foreign Currency
        #     worksheet.write(row, 4, amount or 0.00, num_data_format)  # Amount AED
        #     worksheet.write(row, 5, amount / customer.currency_id.rate if customer.currency_id.rate else 0.0,
        #                     data_format)  # Amount in Foreign Currency
        #     row += 1
        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Top 25 Merchants By Payments.xlsx',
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
