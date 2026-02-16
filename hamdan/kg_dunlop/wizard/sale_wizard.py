# -*- coding: utf-8 -*-
import datetime
from datetime import datetime, timedelta

from dateutil import relativedelta
from dateutil.relativedelta import relativedelta

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes
from base64 import encodebytes
from io import BytesIO

import xlsxwriter

from odoo import models, fields, api


class SaleWizard(models.TransientModel):
    _name = "sale.wizard"

    from_date = fields.Date(string="From Date")
    to_date = fields.Date(string="To Date")

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None, next_month_end_date=None):
        sheet = workbook.add_worksheet('Wizard')
        align_center = workbook.add_format(
            {'border': 2, 'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        align = workbook.add_format({'font_size': 9, 'valign': 'vcenter', 'border': 1, 'align': 'center'})

        sheet.set_column(0, 0, 8)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 10)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 50)
        sheet.set_column(6, 6, 5)
        sheet.set_column(7, 7, 5)
        sheet.set_column(8, 8, 5)
        sheet.set_column(9, 9, 5)
        sheet.set_column(10, 10, 5)
        sheet.set_row(2, 70)
        sheet.write('B3', "CATEGORY", align_center)
        sheet.write('C3', "REP SIZE CODE", align_center)
        sheet.write('D3', "ERP CODE", align_center)
        sheet.write('E3', "FACTORY CODE", align_center)
        sheet.write('F3', "DESCRIPTION", align_center)
        sheet.write('G3', "PR", align_center)
        sheet.write('H3', "SET", align_center)
        sheet.write('I3', "UNIT", align_center)
        sheet.write('J3', "PATTERN", align_center)

        if self.from_date and self.to_date:
            from_month_date = self.from_date
            from_month_name = from_month_date.strftime('%b')

            next_month_date = from_month_date + relativedelta(months=1)
            prev_month_date = from_month_date - relativedelta(months=1)
            end_date = next_month_date.replace(day=1) - timedelta(days=1)
            monthly_list = []
            sheet.write('K3', f'{from_month_name} Cl. Stk', align_center)
            while next_month_date <= self.to_date:
                month_name = next_month_date.strftime('%b')
                prev_month_name = prev_month_date.strftime('%b')
                month_dict = {
                    'month_names': f'{month_name} sales',
                    'monthly_in': f'{prev_month_name} Prod.{month_name} IN',
                    'monthly_cl': f'{month_name} Cl. Stk'
                }
                monthly_list.append(month_dict)
                next_month_date += relativedelta(months=1)
                prev_month_date += relativedelta(months=1)
                start_column = 11
                for i, month_data in enumerate(monthly_list):
                    sheet.write(2, start_column + i * 3, month_data['month_names'], align_center)
                    sheet.write(2, start_column + i * 3 + 1, month_data['monthly_in'], align_center)
                    sheet.write(2, start_column + i * 3 + 2, month_data['monthly_cl'], align_center)
                product_cates = self.env['product.category'].search([])
                for product_cate in product_cates:
                    products = self.env['product.product'].search([('categ_id', '=', product_cate.id)])
                    row = 2
                    col = 0

                    for product in products:
                        product_name = product.name
                        product_category_name = product.categ_id.name
                        closing_stock = self.calculate_monthly_closing_stock(product, next_month_date)
                        sheet.write(row + 1, col + 1, product_category_name, align)
                        sheet.write(row + 1, col + 5, product_name, align)
                        sheet.write(row + 1, col + 10, closing_stock if closing_stock > 0 else 0 , align)

                        row += 1

    def calculate_monthly_closing_stock(self, product, end_date):
        stocks = self.env['stock.move.line'].search([
            ('product_id', '=', product.id),
            ('state', '=', 'done'),
            ('date', '<=', end_date)
        ])

        total_in_qty = 0
        total_out_qty = 0

        if stocks:
            for stock in stocks:
                if stock.date.date() <= self.from_date:
                    in_qty = sum(
                        stock.filtered(lambda line: line.location_dest_id.usage == 'internal').mapped('qty_done'))
                    total_in_qty += in_qty
                    out_qty = sum(stock.filtered(lambda line: line.location_id.usage == 'internal').mapped('qty_done'))
                    total_out_qty += out_qty
        close = total_in_qty - total_out_qty
        return close

    def print_xlsx_report_sale(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Wizard'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }
