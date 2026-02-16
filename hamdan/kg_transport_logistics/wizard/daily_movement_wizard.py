from base64 import encodebytes
from datetime import datetime
from io import BytesIO

import xlsxwriter

from odoo import models, fields, _, api


class DailyMovementWizard(models.TransientModel):
    _name = "daily.movement.wizard"

    company_id = fields.Many2one('res.company', string='Company', required=True)
    date = fields.Date(string='Date', default=fields.Date.today, required=True)
    branch_id = fields.Many2one('res.branch', string='Branch', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Daily Movement')
        heading = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 15, 'valign': 'vcenter', 'align': 'center', 'bg_color': 'c4bd97'})
        align_date = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 12, 'valign': 'vcenter', 'align': 'center', 'bg_color': '8eb4e3'})
        align_center = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 12, 'valign': 'vcenter', 'align': 'center'})
        align_left = workbook.add_format(
            {'font_size': 9, 'valign': 'vcenter', 'align': 'left'})
        align_left_bg = workbook.add_format(
            {'font_size': 9, 'bold': True, 'valign': 'vcenter', 'align': 'left', 'bg_color': 'b9cde5'})
        align = workbook.add_format(
            {'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'left', 'bg_color': 'ddd9c3'})

        sheet.set_column(0, 0, 1)
        sheet.set_column(1, 1, 30)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 15)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 25)
        sheet.set_column(6, 6, 25)
        sheet.set_column(7, 7, 20)
        sheet.set_row(1, 20)
        sheet.set_row(0, 20)
        sheet.set_row(2, 20)
        sheet.set_row(3, 25)
        sheet.set_row(4, 25)
        sheet.set_row(5, 20)
        sheet.set_row(7, 20)
        sheet.merge_range('D4:F4', "Hamdan Transport Division", heading)
        sheet.merge_range('D5:F5', "Muscat Operations", heading)
        sheet.write('H5', "Date: %s" % self.date, align_date)
        sheet.write('B8', "Drivers Name used", align_center)
        sheet.write('C8', "Type of driver", align_center)
        sheet.write('D8', "Vehicle No", align_center)
        sheet.write('E8', "Trailer #", align_center)
        sheet.write('F8', "Customer", align_center)
        sheet.write('G8', "Location", align_center)
        sheet.write('H8', "Revenue Generated", align_center)
        service_order = self.env['transport.quotation'].search([('state', '=', 'service_order'),
                                                                ('company_id', '=', self.company_id.id)])
        transport_dict = {}
        if service_order:
            for rec in service_order:
                if rec.date == self.date and rec.branch_id == self.branch_id:
                    customer = rec.partner_id.name
                    if customer not in transport_dict:
                        transport_dict[customer] = []
                    for line in rec.journey.vehicle_ids:
                        driver_name = line.driver_id.name
                        type_of_driver = line.vehicle_id.category_id.name
                        vehicle = line.vehicle_no
                        trailer_no = line.trailer_no
                        location = rec.journey.location_dest_id.name

                        revenue_generated = sum(
                            float(line_id.revenue_per_move_ro)
                            for line_id in rec.costing_sheet_line_ids
                        )

                        transport = {
                            'driver_name': driver_name,
                            'type_of_driver': type_of_driver,
                            'vehicle': vehicle,
                            'trailer_no': trailer_no,
                            'customer': customer,
                            'location': location,
                            'revenue_generated': revenue_generated
                        }
                        transport_dict[customer].append(transport)
        row = 8
        col = 1
        head_row = 8
        grand_total = 0

        for customer, customer_data_list in transport_dict.items():
            sheet.write(head_row, col, customer, align_left_bg)
            total = 0
            for customer_data in customer_data_list:
                sheet.write(row + 1, col, customer_data['driver_name'] or '', align_left)
                sheet.write(row + 1, col + 1, customer_data['type_of_driver'] or '', align_left)
                sheet.write(row + 1, col + 2, customer_data['vehicle'] or '', align_left)
                sheet.write(row + 1, col + 3, customer_data['trailer_no'] or '', align_left)
                sheet.write(row + 1, col + 4, customer_data['customer'] or '', align_left)
                sheet.write(row + 1, col + 5, customer_data['location'] or '', align_left)
                sheet.write(row + 1, col + 6, customer_data['revenue_generated'] or '', align_left)
                row += 1
                total += customer_data['revenue_generated']
            grand_total += total
            sheet.write(row + 1, col + 5, "Total", align)
            sheet.write(row + 1, col + 6, total, align)
            row += 1

            head_row += len(customer_data_list) + 2
            row += 1
        sheet.write(row + 1, col + 5, "Grand Total", align)
        sheet.write(row + 1, col + 6, grand_total, align)

    def print_daily_movement_report(self):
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
        report_name = 'Daily Movement'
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
