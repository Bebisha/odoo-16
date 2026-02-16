# -*- coding: utf-8 -*-
import datetime
from datetime import datetime, date

from xlsxwriter import workbook

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes
from base64 import encodebytes
from io import BytesIO

import xlsxwriter

from odoo import models, fields, api


class SummaryOfSalaryWizard(models.TransientModel):
    _name = "summary.of.salary.wizard"

    date = fields.Date(string="Date")
    company_id = fields.Many2one('res.company', string="Company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Summary Of Salary')
        heading = workbook.add_format(
            {'bold': True, 'font_size': 12, 'valign': 'vcenter', 'align': 'center'})

        align_center = workbook.add_format(
            {'border': 2, 'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'center'})
        align_left = workbook.add_format(
            {'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'left'})

        sheet.set_column(0, 0, 1)
        sheet.set_column(1, 1, 6)
        sheet.set_column(2, 2, 6)
        sheet.set_column(3, 3, 50)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 10)
        sheet.set_column(6, 6, 2)
        sheet.set_row(1, 23)
        sheet.set_row(0, 23)
        sheet.set_row(2, 23)
        sheet.set_row(3, 23)
        sheet.set_row(5, 23)
        sheet.set_row(7, 23)
        sheet.write('E1', "Date: %s" % self.date, align_left)
        sheet.merge_range('B2:F2', "Division Name", heading)
        sheet.merge_range('B4:F4', "EMPLOYEES MONTHLY SALARY PAYMENTS - : %s" % self.date, align_left)
        sheet.merge_range('B6:F6', "SUMMARY OF TRANSFERS", align_left)
        row = 7
        col = 2

        sheet.write(row + 1, col, "S. NO.", align_center)
        sheet.write(row + 1, col + 1, "Name of the Bank", align_center)
        sheet.write(row + 1, col + 2, " Amount RO.", align_center)
        sheet.merge_range(row + 2, col, row + 2, col + 1, "Total for the Bank", align_center)

    def print_xlsx_report_summary_of_salary(self):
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
        report_name = 'Summary Of Salary'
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
