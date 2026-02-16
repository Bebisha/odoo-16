from base64 import encodebytes
from collections import defaultdict
from datetime import datetime, timedelta
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class BranchWiseSale(models.TransientModel):
    _name = "branch.wise.sale"

    from_date = fields.Date('From Date', required=True)
    to_date = fields.Date('To Date', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        date_style = workbook.add_format(
            {'align': 'center', 'num_format': 'dd mmm yy',
             'border': 1, 'valign': 'vcenter'})

        sheet = workbook.add_worksheet("Branch Wise Sale Report")
        cell_format = workbook.add_format({'font_size': '10px', 'border': 1, })
        heading = workbook.add_format(
            {'font_size': '15px', 'align': 'center', 'valign': 'vcenter', 'border': 1, 'text_wrap': True,
             })
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px', 'valign': 'vcenter', 'font_color': 'black',
             'border': 1,
             })
        bold = workbook.add_format(
            {'align': 'right', 'bold': True, 'valign': 'vcenter', 'font_color': 'black',
             'border': 1,
             })

        sheet.set_row(0, 50)
        sheet.set_column(0, 0, 12)
        sheet.write(0, 0, 'Date', head)
        date_list = []
        current_date = self.from_date
        while current_date <= self.to_date:
            date_list.append(current_date)
            current_date += timedelta(days=1)
        row = 1
        for date in date_list:
            sheet.write(row, 0, date, date_style)
            row += 1
        sheet.write(row, 0, 'Total', bold)
        sheet.set_column(row, row, 12)

        branch_col = 1
        branches = self.env['res.branch'].search([('company_id', '=', self.company_id.id)])
        row_sums = [0] * len(date_list)
        for branch in branches:
            sheet.write(0, branch_col, branch.name, heading)
            sheet.set_column(branch_col, branch_col, 12)
            branch_col += 1
            branch_services = self.env['transport.quotation'].search([
                ('state', '=', 'service_order'),
                ('date', '>=', self.from_date),
                ('date', '<=', self.to_date),
                ('branch_id', '=', branch.id),
                ('company_id', '=', self.company_id.id)
            ])
            branch_totals = [0] * len(date_list)
            for idx, date in enumerate(date_list):
                branch_total = 0
                for service in branch_services:
                    if date == service.date:
                        branch_total += service.amount_total
                        branch_totals[idx] += service.amount_total
                        row_sums[idx] += service.amount_total
                sheet.write(idx + 1, branch_col - 1, branch_total, cell_format)

            branch_total = sum(branch_totals)
            sheet.write(len(date_list) + 1, branch_col - 1, branch_total, bold)

        for idx, total in enumerate(row_sums):
            sheet.write(idx + 1, branch_col, total, bold)
        all_grand_total = sum(row_sums)
        sheet.write(len(row_sums) + 1, branch_col, all_grand_total, bold)
        sheet.write(0, branch_col, 'Total', head)

        type_col = branch_col + 1
        types = self.env['service.type'].search([])
        for type in types:
            sheet.write(0, type_col, type.name, heading)
            sheet.set_column(type_col, type_col, 12)
            type_col += 1
            branch_services = self.env['transport.quotation'].search([
                ('state', '=', 'service_order'),
                ('date', '>=', self.from_date),
                ('date', '<=', self.to_date),
                ('quotation_type_id', '=', type.id)
            ])
            type_totals = [0] * len(date_list)
            for idx, date in enumerate(date_list):
                type_total = 0
                for service in branch_services:
                    if date == service.date:
                        type_total += service.amount_total
                        type_totals[idx] += service.amount_total
                sheet.write(idx + 1, type_col - 1, type_total, bold)

            type_total = sum(type_totals)
            sheet.write(len(date_list) + 1, type_col - 1, type_total, bold)

    def print_xlsx_report(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_modeaccount.movel': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Branch Wise Sale Report'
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
