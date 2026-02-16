from base64 import encodebytes
from datetime import datetime
from io import BytesIO

import xlsxwriter
from bs4 import BeautifulSoup

from odoo import models, fields, _, api


class DVMRMuscatWizard(models.TransientModel):
    _name = "dvmr.muscat.wizard"

    company_id = fields.Many2one('res.company', string='Company', required=True)
    date = fields.Date(string='Date', default=fields.Date.today, required=True)
    branch_id = fields.Many2one('res.branch', string='Branch', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('DVMR Muscat')
        heading = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 15, 'valign': 'vcenter', 'align': 'center',
             'bg_color': 'ffc000'})
        align_center = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 12, 'valign': 'vcenter', 'align': 'center', 'bg_color': 'd9d9d9',
             'color': '#0070C0'})
        align_left = workbook.add_format(
            {'font_size': 9, 'valign': 'vcenter', 'align': 'left', 'border': 1})
        align_cen = workbook.add_format(
            {'font_size': 9, 'valign': 'vcenter', 'align': 'center', 'border': 1})
        align_left_bg = workbook.add_format(
            {'font_size': 9, 'bold': True, 'valign': 'vcenter', 'align': 'left', 'bg_color': 'b9cde5', 'color': 'red'})
        align = workbook.add_format(
            {'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'right', 'bg_color': 'd9d9d9',
             'color': '#C00000'})
        align_c = workbook.add_format(
            {'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'center', 'bg_color': 'd9d9d9',
             'color': '#C00000'})
        date_style = workbook.add_format(
            {'align': 'center', 'num_format': 'dd/mm/yyyy',
             'font_size': 9, 'valign': 'vcenter', 'border': 1})
        fleet_align_center = workbook.add_format(
            {'bold': True, 'font_size': 12, 'valign': 'vcenter', 'align': 'center',
             'color': '#0070C0'})
        fleet_align_left = workbook.add_format(
            {'font_size': 9, 'valign': 'vcenter', 'align': 'left', 'border': 1})
        fleet_date_style = workbook.add_format(
            {'align': 'center', 'num_format': 'dd/mm/yyyy',
             'font_size': 9, 'valign': 'vcenter', 'border': 1})
        sheet.set_column(0, 0, 5)
        sheet.set_column(1, 1, 15)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 15)
        sheet.set_column(4, 4, 20)
        sheet.set_column(5, 5, 30)
        sheet.set_column(6, 6, 15)
        sheet.set_column(7, 7, 20)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 20)
        sheet.set_column(10, 10, 15)
        sheet.set_column(11, 11, 15)
        sheet.set_column(12, 12, 15)
        sheet.set_row(0, 30)
        sheet.set_row(1, 20)
        sheet.set_row(2, 25)
        sheet.set_row(3, 20)
        sheet.set_row(4, 20)
        sheet.set_row(5, 20)
        sheet.set_row(7, 20)
        sheet.merge_range('A1:M1', "HAMDAN TRANSPORT DIVISION", heading)
        sheet.merge_range('A2:M2', "HTD DAILY MOVEMENT OF VEHICLE AND REVENUE", heading)
        sheet.merge_range('A3:M3', "(Muscat Operations)", heading)
        sheet.write('A5', "S.N", align_center)
        sheet.write('B5', "VEHICLE NO.", align_center)
        sheet.write('C5', "TRAILER NO.", align_center)
        sheet.write('D5', "TYPE", align_center)
        sheet.write('E5', "DRIVER'S NAME", align_center)
        sheet.write('F5', "STATUS/MOVEMENT", align_center)
        sheet.write('G5', "DAYS VOR", align_center)
        sheet.write('H5', "MULKIYA EXPIRY", align_center)
        sheet.write('I5', "RAS/ OXY EXPIRY", align_center)
        sheet.write('J5', "DAILY REVENUE", align_center)
        sheet.write('K5', "REMARKS", align_center)
        sheet.write('L5', "RAISED HTI #", align_center)
        sheet.write('M5', "REMARKS", align_center)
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
                        vehicle_no = line.vehicle_no
                        driver_name = line.driver_id.name
                        type = line.vehicle_id.category_id.name
                        trailer_no = line.trailer_no
                        mulqia_expiry_date = line.vehicle_id.attachment_expiry_date
                        daily_revenue = rec.amount_total

                        transport = {

                            'vehicle_no': vehicle_no,
                            'trailer_no': trailer_no,
                            'type': type,
                            'driver_name': driver_name,
                            'mulqia_expiry_date': mulqia_expiry_date,
                            'daily_revenue': daily_revenue,

                        }
                        transport_dict[customer].append(transport)

        row = 5
        col = 0
        head_row = 5
        grand_total = 0

        for customer, customer_data_list in transport_dict.items():
            sheet.merge_range(head_row, col, head_row, col + 2, customer, align_left_bg)
            total = 0
            for customer_data in customer_data_list:
                sheet.write(row + 1, col + 1, customer_data['vehicle_no'] or '', align_left)
                sheet.write(row + 1, col + 2, customer_data['trailer_no'] or '', align_left)
                sheet.write(row + 1, col + 3, customer_data['type'] or '', align_left)
                sheet.write(row + 1, col + 4, customer_data['driver_name'] or '', align_left)
                sheet.write(row + 1, col + 5, '', align_left)  # Add STATUS/MOVEMENT
                sheet.write(row + 1, col + 6, '', align_left)  # Add DAYS VOR
                sheet.write(row + 1, col + 7, customer_data['mulqia_expiry_date'] or '', date_style)
                sheet.write(row + 1, col + 8, '', align_left)  # Add RAS/ OXY EXPIRY
                sheet.write(row + 1, col + 9, customer_data['daily_revenue'] or '', align_cen)
                sheet.write(row + 1, col + 10, '', align_left)  # Add REMARKS
                sheet.write(row + 1, col + 11, '', align_left)  # Add RAISED HTI #
                sheet.write(row + 1, col + 12, '', align_left)  # Add REMARKS

                row += 1
                total += customer_data['daily_revenue']
            grand_total += total
            row += 1

            head_row += len(customer_data_list) + 2
            row += 1
        sheet.merge_range(row + 1, col, row + 1, col + 8, "Grand Total", align)
        sheet.write(row + 1, col + 9, grand_total, align_c)

        fleet_dict = {}
        scrap_dict = {}
        if service_order:
            for rec in service_order:
                if rec.date == self.date and rec.branch_id == self.branch_id:
                    customer = rec.partner_id.name
                    if customer not in fleet_dict:
                        fleet_dict[customer] = []
                    if customer not in scrap_dict:
                        scrap_dict[customer] = []

                    for line in rec.journey.vehicle_ids:
                        fleets = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
                        for fleet in fleets:
                            if line.vehicle_id.state_id.id == fleet.id:
                                vehicle_no = line.vehicle_no
                                driver_name = line.driver_id.name
                                type = line.vehicle_id.category_id.name
                                trailer_no = line.trailer_no
                                mulqia_expiry_date = line.vehicle_id.attachment_expiry_date
                                daily_revenue = rec.amount_total
                                fleet = {

                                    'vehicle_no': vehicle_no,
                                    'trailer_no': trailer_no,
                                    'type': type,
                                    'driver_name': driver_name,
                                    'mulqia_expiry_date': mulqia_expiry_date,
                                    'daily_revenue': daily_revenue,

                                }
                                fleet_dict[customer].append(fleet)
                        if line.vehicle_id.is_scrap:
                            vehicle_no = line.vehicle_no
                            driver_name = line.driver_id.name
                            type = line.vehicle_id.category_id.name
                            trailer_no = line.trailer_no
                            mulqia_expiry_date = line.vehicle_id.attachment_expiry_date
                            daily_revenue = rec.amount_total
                            scrap = {

                                'vehicle_no': vehicle_no,
                                'trailer_no': trailer_no,
                                'type': type,
                                'driver_name': driver_name,
                                'mulqia_expiry_date': mulqia_expiry_date,
                                'daily_revenue': daily_revenue,

                            }
                            scrap_dict[customer].append(scrap)

        fleet_row = row
        col = 0
        if fleet_dict:

            sheet.merge_range(fleet_row + 3, col + 1, fleet_row + 3, col + 2, "STANDBY ASSETS:", fleet_align_center)
            for customer, customer_data_list in fleet_dict.items():

                for customer_data in customer_data_list:
                    sheet.write(fleet_row + 5, col + 1, customer_data['vehicle_no'] or '', fleet_align_left)
                    sheet.write(fleet_row + 5, col + 2, customer_data['trailer_no'] or '', fleet_align_left)
                    sheet.write(fleet_row + 5, col + 3, customer_data['type'] or '', fleet_align_left)
                    sheet.write(fleet_row + 5, col + 4, customer_data['driver_name'] or '', fleet_align_left)
                    sheet.write(fleet_row + 5, col + 5, '', fleet_align_left)  # Add STATUS/MOVEMENT
                    sheet.write(fleet_row + 5, col + 6, '', fleet_align_left)  # Add DAYS VOR
                    sheet.write(fleet_row + 5, col + 7, customer_data['mulqia_expiry_date'] or '', fleet_date_style)
                    sheet.write(fleet_row + 5, col + 8, '', fleet_date_style)  # Add RAS/ OXY EXPIRY
                    sheet.write(fleet_row + 5, col + 9, customer_data['daily_revenue'] or '', fleet_align_left)
                    sheet.write(row + 1, col + 10, '', fleet_align_left)  # Add REMARKS
                    sheet.write(row + 1, col + 11, '', fleet_align_left)  # Add RAISED HTI #
                    sheet.write(row + 1, col + 12, '', fleet_align_left)  # Add REMARKS
                    fleet_row += 1

        scrap_row = fleet_row
        col = 0
        if scrap_dict:
            sheet.merge_range(scrap_row + 8, col + 1, scrap_row + 8, col + 3, "SUBJECT FOR APPROVAL TO SCRAP",
                              fleet_align_center)
            for customer, customer_data_list in scrap_dict.items():
                for customer_data in customer_data_list:
                    sheet.write(scrap_row + 10, col + 1, customer_data['vehicle_no'] or '', fleet_align_left)
                    sheet.write(scrap_row + 10, col + 2, customer_data['trailer_no'] or '', fleet_align_left)
                    sheet.write(scrap_row + 10, col + 3, customer_data['type'] or '', fleet_align_left)
                    sheet.write(scrap_row + 10, col + 4, customer_data['driver_name'] or '', fleet_align_left)
                    sheet.write(scrap_row + 10, col + 5, '', fleet_align_left)  # Add STATUS/MOVEMENT
                    sheet.write(scrap_row + 10, col + 6, '', fleet_align_left)  # Add DAYS VOR
                    sheet.write(scrap_row + 10, col + 7, customer_data['mulqia_expiry_date'] or '', fleet_date_style)
                    sheet.write(scrap_row + 10, col + 8, '', fleet_date_style)  # add RAS/ OXY EXPIRY
                    sheet.write(scrap_row + 10, col + 9, customer_data['daily_revenue'] or '', fleet_align_left)
                    sheet.write(row + 1, col + 10, '', fleet_align_left)  # Add REMARKS
                    sheet.write(row + 1, col + 11, '', fleet_align_left)  # Add RAISED HTI #
                    sheet.write(row + 1, col + 12, '', fleet_align_left)  # Add REMARKS

                    scrap_row += 1

    def print_daily_vehicle_movement_report(self):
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
        report_name = 'DVMR Muscat'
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
