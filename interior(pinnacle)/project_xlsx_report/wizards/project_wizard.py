# -*- coding: utf-8 -*-
from base64 import encodebytes
from datetime import datetime, date
from io import BytesIO
import calendar
import xlsxwriter

from odoo import models, fields, api


class ProjectXlsxReport(models.TransientModel):
    _name = 'project.xlsx_report'

    @api.model
    def year_selection(self):
        year = 2000
        year_list = []
        while year != 2100:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string='Year', default=str(date.today().year))
    from_date = fields.Date()
    to_date = fields.Date()
    # to_date = fields.Char(compute='get_year')
    current_date = fields.Char(default=date.today().year)

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('year')
    def get_start_end_year(self):
        if self.year == self.current_date:
            start = '01-01-' + str(self.year)
            end = date.today()
            self.from_date = datetime.strptime(start, '%d-%m-%Y')
            self.to_date = end
        elif self.year <= self.current_date:
            start = '01-01-' + str(self.year)
            end = '31-12-' + str(self.year)

            self.from_date = datetime.strptime(start, '%d-%m-%Y')
            self.to_date = datetime.strptime(end, '%d-%m-%Y')

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('PROJECT XLSX REPORT')

        if self.from_date and self.to_date:
            from_month = self.from_date.month
            to_month = self.to_date.month
            diff = (to_month - from_month)
            row = 0
            col = 0
            for rec in range(1, diff + 2):
                project = self.env['project.project'].search([])
                format11 = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'center'})
                date_style = workbook.add_format({'border': 1, 'text_wrap': True, 'num_format': 'dd-mm-yyyy'})
                border_text_centr = workbook.add_format(
                    {'border': 2, 'align': 'center', 'font_size': 14, 'bold': True, 'font_color': 'white',
                     'bg_color': '#203864'})
                format12 = workbook.add_format(
                    {'border': 2, 'align': 'center', 'font_size': 12, 'font_color': 'white',
                     'bg_color': '#203864'})

                sheet.merge_range(row, 0, row + 2, 1, 'Date', border_text_centr)
                sheet.merge_range(row, 2, row + 2, 3, 'Proj/Eng', border_text_centr)
                sheet.merge_range(row, 4, row + 2, 5, 'Sale s Person', border_text_centr)
                sheet.merge_range(row, 6, row + 2, 7, 'Proj/Num', border_text_centr)
                sheet.merge_range(row, 8, row + 2, 12, 'Projects Registered', border_text_centr)
                sheet.merge_range(row, 13, row + 2, 15, 'Variation Proj  2021', border_text_centr)
                sheet.merge_range(row, 16, row + 2, 18, 'Contract Value', border_text_centr)
                sheet.merge_range(row, 19, row + 2, 20, 'Invoiced', border_text_centr)
                sheet.merge_range(row, 21, row + 2, 23, 'Pending to be invoice', border_text_centr)
                sheet.merge_range(row, 24, row + 2, 26, 'Quote ref', border_text_centr)
                sheet.merge_range(row, 27, row + 2, 29, 'LPO', border_text_centr)
                sheet.merge_range(row, 30, row + 2, 32, 'Remark', border_text_centr)
                project = self.env['project.project'].search([])
                for i in project:
                    if i.date_start:
                        month = i.filtered(lambda record:
                                           datetime.strptime(
                                               str(record.date_start), '%Y-%m-%d').month == rec)
                        if month:
                            sheet.merge_range(row + 3, col, row + 3, col + 1, i.date_start, date_style)
                            sheet.merge_range(row + 3, col + 2, row + 3, col + 3, i.user_id.name, format11)
                            sheet.merge_range(row + 3, col + 4, row + 3, col + 5, '', format11)
                            sheet.merge_range(row + 3, col + 6, row + 3, col + 7, i.name, format11)
                            sheet.merge_range(row + 3, col + 8, row + 3, col + 12, '', format11)
                            sheet.merge_range(row + 3, col + 13, row + 3, col + 15, '', format11)
                            sheet.merge_range(row + 3, col + 16, row + 3, col + 18, '', format11)
                            sheet.merge_range(row + 3, col + 19, row + 3, col + 20, '', format11)
                            sheet.merge_range(row + 3, col + 21, row + 3, col + 23, '', format11)
                            sheet.merge_range(row + 3, col + 24, row + 3, col + 26, '', format11)
                            sheet.merge_range(row + 3, col + 27, row + 3, col + 29, '', format11)
                            sheet.merge_range(row + 3, col + 30, row + 3, col + 32, '', format11)
                            row += 1
                    sheet.merge_range(row + 3, 8, row + 3, 12, 'Total Registration month of', format12)
                    sheet.merge_range(row + 3, 13, row + 3, 15, '', format12)
                    sheet.merge_range(row + 3, 16, row + 3, 18, '', format12)
                    sheet.merge_range(row + 4, 13, row + 4, 15, 'AED', border_text_centr)
                    sheet.merge_range(row + 4, 16, row + 4, 18, ' ', border_text_centr)
                      
                row += 5

    def xlsx_report(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            # 'output_type': self.read()[0]['output_type'][0],

            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)
        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Project XLSX Report'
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
#
