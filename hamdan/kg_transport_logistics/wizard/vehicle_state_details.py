from base64 import encodebytes
from collections import defaultdict
from datetime import datetime, timedelta
from io import BytesIO

from odoo import models, fields

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class VehicleStateDetails(models.TransientModel):
    _name = "vehicle.state.details"

    from_date = fields.Date('From Date', required=True)
    to_date = fields.Date('To Date', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        month_align = workbook.add_format(
            {'align': 'center', 'num_format': 'mmmm', 'bold': True,
             'border': 1, 'valign': 'vcenter', 'bg_color': '#6cbd76',  'font_color': 'red'})
        date_style = workbook.add_format(
            {'align': 'center', 'num_format': 'dd/mm/yyyy',
             'border': 1, 'valign': 'vcenter'})
        sheet = workbook.add_worksheet("Vehicle State Details Report")
        head = workbook.add_format(
            {'align': 'center', 'font_size': '12px', 'valign': 'vcenter', 'font_color': 'black',
             'border': 1, 'bg_color': '#24a1d6'
             })
        cell_format_left = workbook.add_format(
            {'align': 'left', 'font_size': '12px', 'valign': 'vcenter', 'font_color': 'black',
             'border': 1,
             })
        cell_format = workbook.add_format(
            {'align': 'center', 'font_size': '12px', 'valign': 'vcenter', 'font_color': 'black',
             'border': 1,
             })
        sheet.write(0, 0, 'SL NO', head)
        sheet.write(0, 1, 'REG NO', head)
        sheet.write(0, 2, 'MAKE', head)
        sheet.write(0, 3, 'OPERATION', head)
        sheet.write(0, 4, 'ROP EXPIRY', head)
        sheet.write(0, 5, 'RAS/OXY EXPIRY', head)
        sheet.write(0, 6, 'MPI', head)
        sheet.set_row(0, 25)
        sheet.set_column(0, 0, 7)
        sheet.set_column(1, 1, 7)
        sheet.set_column(2, 2, 7)
        sheet.set_column(3, 3, 16)
        sheet.set_column(4, 4, 16)
        sheet.set_column(5, 5, 16)
        sheet.set_column(6, 6, 20)
        month_ranges = []
        from_date = self.from_date
        to_date = self.to_date
        while from_date <= to_date:
            month_start = from_date.replace(day=1)
            next_month = (from_date + timedelta(days=32)).replace(day=1)
            month_ranges.append({'month_name': month_start.strftime('%B'),
                                 'month_num': month_start.strftime('%m')})
            from_date = next_month
        month_row = 1

        for months in month_ranges:
            sheet.merge_range(month_row, 0, month_row, 6, months['month_name'].upper(), month_align)
            vehicles = self.env['fleet.vehicle'].search([])
            index_by_month = defaultdict(int)
            row = month_row + 1
            for vehicle in vehicles:
                if vehicle.attachment_expiry_date:
                    if vehicle.attachment_expiry_date.strftime('%m') == months['month_num']:
                        index_by_month[months['month_name']] += 1
                        index = index_by_month[months['month_name']]
                        sheet.write(row, 0, index, cell_format)
                        sheet.write(row, 1, vehicle.license_plate or '', cell_format)
                        sheet.write(row, 2, vehicle.model_id.name or '', cell_format_left)
                        sheet.write(row, 3, vehicle.branch_id.name or '', cell_format_left)
                        sheet.write(row, 4, vehicle.attachment_expiry_date or '', date_style)
                        sheet.write(row, 5, '', date_style)
                        sheet.write(row, 6, '', date_style)
                        row += 1
            month_row = row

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
        report_name = 'Vehicle State Details Report'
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
