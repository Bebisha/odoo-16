from odoo import models, _
from odoo.http import request
import xlsxwriter
import io
import base64




class ProductProduct(models.Model):
    _inherit = "product.product"

    def download_product_xls(self):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Product List')

        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'text_wrap': True, 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:D1', 'List of Product', title_format)

        headers = ['Retailer Code', 'Retailer Name', 'Product Code', 'Product Name', 'Brand Currency', 'Region']

        worksheet.set_column('A:A', 15)
        worksheet.set_column('B:B', 25)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 35)
        worksheet.set_column('E:E', 20)
        worksheet.set_column('F:F', 15)

        worksheet.write_row('A3', headers, header_format)
        worksheet.set_row(0,30)
        worksheet.set_row(2,20)

        row = 3
        product_list = self.env['product.product'].search([])

        for product in product_list:
            worksheet.write(row, 0, product.retailer_id.id or '', data_format)
            worksheet.write(row, 1, product.retailer_id.name or '', data_format)
            worksheet.write(row, 2, product.product_code or '', data_format)
            worksheet.write(row, 3, product.name or '', data_format)
            worksheet.write(row, 4, product.ygg_currency_id.name or '', data_format)
            worksheet.write(row, 5, product.region_id.name or '', data_format)
            row += 1

        # Close the workbook
        workbook.close()
        output.seek(0)

        # Encode the file as base64
        file_data = base64.b64encode(output.read())
        output.close()

        # Save the file as an attachment
        attachment = self.env['ir.attachment'].create({
            'name': 'List of Product.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'product.product',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }

