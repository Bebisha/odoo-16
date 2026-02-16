import calendar
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class VehicleUtilizationReport(models.TransientModel):
    _name = 'vehicle.utilization.report'
    _description = "Vehicle Utilization Report"

    date = fields.Date('Date')

    type = fields.Many2one('fleet.vehicle.model.category' )
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True, readonly=True)
    fileout = fields.Binary('File', readonly=True)
    summary = fields.Boolean('Summary')

    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('%s' % self.type.name)
        type_heading = workbook.add_format(
            {'bold': True, 'font_size': 13, 'font_color': 'white', 'bg_color': '#405580', 'valign': 'vcenter',
             'border': 1, 'align': 'center', 'text_wrap': True})
        not_working_head_align = workbook.add_format(
            {'bold': True, 'font_size': 13, 'bg_color': '#fa9d5a', 'valign': 'vcenter', 'border': 1,
             'align': 'center', 'text_wrap': True})
        sub_head = workbook.add_format(
            {'bold': True, 'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'center', 'text_wrap': True,
             'bg_color': '#dce6f2'})
        align_left = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'left', 'text_wrap': True})
        align_center = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'center', 'text_wrap': True})
        vor_align_left = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'left', 'text_wrap': True,
             'bg_color': 'yellow'})
        vor_align_center = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'center', 'text_wrap': True,
             'bg_color': 'yellow'})
        summary_main_heading = workbook.add_format(
            {'bold': True, 'font_size': 13, 'bg_color': '#00a86b', 'valign': 'vcenter', 'border': 1,
             'align': 'center', 'text_wrap': True})
        summary_date_align = workbook.add_format(
            {'bold': True, 'font_size': 10, 'bg_color': '#33CCFF', 'valign': 'vcenter', 'font_color': 'red',
             'border': 1, 'align': 'center', 'text_wrap': True})
        summary_sub_head_left = workbook.add_format(
            {'bold': True, 'font_size': 10, 'bg_color': '#BCDD5A', 'valign': 'vcenter',
             'border': 1, 'align': 'left', 'text_wrap': True})
        summary_sub_head_center = workbook.add_format(
            {'bold': True, 'font_size': 10, 'bg_color': '#BCDD5A', 'valign': 'vcenter',
             'border': 1, 'align': 'center', 'text_wrap': True})
        summary_align_with_bold = workbook.add_format(
            {'bold': True, 'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'left', 'text_wrap': True})
        summary_align_without_bold = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'left', 'text_wrap': True})
        summary_total_amt = workbook.add_format(
            {'bold': True, 'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'center', 'font_color': 'red',
             'text_wrap': True})
        summary_count_align = workbook.add_format(
            {'bold': True, 'font_size': 10, 'valign': 'vcenter', 'border': 1, 'align': 'center', 'text_wrap': True})

        if self.summary:
            sheet.set_column(0, 0, 80)
            sheet.set_column(1, 1, 40)
            in_use_state = self.env['fleet.vehicle.state'].search([('is_inuse', '=', True)])
            vor_state = self.env['fleet.vehicle.state'].search([('is_vor', '=', True)])
            idle = self.env['fleet.vehicle.state'].search([('is_available', '=', True)])
            dployed = self.env['fleet.vehicle'].search_count(
                [('state_id', '=', in_use_state.id)])
            vor = self.env['fleet.vehicle'].search_count(
                [('state_id', '=', vor_state.id)])
            standby = self.env['fleet.vehicle'].search_count(
                [('state_id', '=', idle.id)])

            particular_total = dployed + vor + standby
            standby_driver = self.env['fleet.vehicle'].search_count(
                [('state_id', '=', idle.id), ('driver_id', '=', False)])
            fleet_id = self.env['fleet.vehicle'].search([('state_id', '=', in_use_state.id)])
            allocate_count = 0
            for fleet in fleet_id:
                allocate_count += self.env['journey.plan'].search_count(
                    [('selected_vehicle_ids', 'in', fleet.id), ('state', '=', 'done'),
                     ('date', '<=', self.date)])
            break_standby_total = standby_driver + standby + allocate_count

            sheet.merge_range('A1:B3', "Transport Division - Vehicle Utilization", summary_main_heading)
            sheet.write('B4', self.date.strftime('%d %b %Y'), summary_date_align)
            sheet.write('A5', 'Particulars', summary_sub_head_left)
            sheet.write('B5', 'No. of Vehicles', summary_sub_head_center)
            sheet.write('A6', "Total No. of Vehicles : O/F, Winches,PM's, Cranes & Fork Lift Etc",
                        summary_align_without_bold)
            sheet.write('B6', particular_total, summary_total_amt)
            sheet.write('A7', "Less:", summary_align_with_bold)
            sheet.write('B7', "", summary_count_align)
            sheet.write('A8', "Deployed", summary_align_without_bold)
            sheet.write('B8', dployed, summary_count_align)
            sheet.write('A9', "IDLE/STANDBY Assets", summary_align_without_bold)
            sheet.write('B9', standby, summary_count_align)
            sheet.write('A10', "Waiting for Update (OPAL PASSING)", summary_align_without_bold)
            sheet.write('B10', "", summary_count_align)  # need to add
            sheet.write('A11', "Internal/OWN use", summary_align_without_bold)
            sheet.write('B11', " ", summary_count_align)  # need to add
            sheet.write('A12', "Vehicle Off Road Vehicles - VOR", summary_align_without_bold)
            sheet.write('B12', vor, summary_count_align)
            sheet.write('A13', "ROP Passing/Renewal/Breakdown", summary_align_without_bold)
            sheet.write('B13', " ", summary_count_align)  # need to add
            sheet.write('A14', "Total", summary_align_with_bold)
            sheet.write('B14', particular_total, summary_total_amt)

            sheet.write('A16', "Break-up of : No Business/Standby/No Driver/Allocated Assets", summary_sub_head_left)
            sheet.write('B16', self.date.strftime('%d %b %Y'), summary_date_align)
            sheet.write('A17', "No business", summary_align_without_bold)
            sheet.write('B17', standby, summary_count_align)
            sheet.write('A18', "Stand-by for No driver/No Qualified driver", summary_align_without_bold)
            sheet.write('B18', standby_driver, summary_count_align)
            sheet.write('A19', "Allocated vehicles", summary_align_without_bold)
            sheet.write('B19', allocate_count, summary_count_align)
            sheet.write('A20', "Total", summary_align_with_bold)
            sheet.write('B20', break_standby_total, summary_total_amt)

            sheet.write('A22', "Trailers", summary_sub_head_left)
            sheet.write('B22', self.date.strftime('%d %b %Y'), summary_date_align)  # need to add
            sheet.write('A23', "Total No. of Trailers: 40ft Flatbeds, Boxtrailers, Lowbeds, Winch Trailers",
                        summary_align_without_bold)
            sheet.write('B23', '', summary_total_amt)  # need to add
            sheet.write('A24', "Less:", summary_align_with_bold)
            sheet.write('B24', " ", summary_count_align)
            sheet.write('A25', "Deployed", summary_align_without_bold)
            sheet.write('B25', '', summary_count_align)  # need to add
            sheet.write('A26', "IDLE/STANDBY Assets of Trailers", summary_align_without_bold)
            sheet.write('B26', '', summary_count_align)  # need to add
            sheet.write('A27', "Waiting for Update (RAS PASSING)", summary_align_without_bold)
            sheet.write('B27', " ", summary_count_align)  # need to add
            sheet.write('A28', "Internal/OWN use of Trailers", summary_align_without_bold)
            sheet.write('B28', " ", summary_count_align)  # need to add
            sheet.write('A29', "Vehicle Off Road Trailers - VOR ", summary_align_without_bold)
            sheet.write('B29', '', summary_count_align)  # need to add
            sheet.write('A30', "ROP Passing/Renewal", summary_align_without_bold)
            sheet.write('B30', " ", summary_count_align)  # need to add
            sheet.write('A31', "Total", summary_align_with_bold)
            sheet.write('B31', '', summary_total_amt)  # need to add

        else:
            ops = self.env['fleet.vehicle.model.category'].search([('name', '=', 'ops supporting vehicle')])
            if ops != self.type:
                sheet.merge_range('A1:G2', "%s" % self.type.name.capitalize(), type_heading)
                sheet.merge_range('H1:N2', "Not in working condition Due to", not_working_head_align)

                sheet.set_row(2, 25)
                sheet.set_column(0, 0, 7)
                sheet.set_column(1, 1, 9)
                sheet.set_column(2, 2, 30)
                sheet.set_column(3, 3, 30)
                sheet.set_column(4, 4, 30)
                sheet.set_column(5, 5, 15)
                sheet.set_column(6, 6, 30)
                sheet.set_column(7, 7, 25)
                sheet.set_column(8, 8, 15)
                sheet.set_column(9, 9, 15)
                sheet.set_column(11, 11, 15)
                sheet.set_column(12, 12, 20)
                sheet.set_column(13, 13, 25)
                sheet.write("A3", "SL. No.", sub_head)
                sheet.write("B3", "Reg No", sub_head)
                sheet.write("C3", "Veh type", sub_head)
                sheet.write("D3", "Driver Name", sub_head)
                sheet.write("E3", "Location", sub_head)
                sheet.write("F3", "Status", sub_head)
                sheet.write("G3", "Deployed at", sub_head)
                sheet.write("H3", "REASON", sub_head)
                sheet.write("I3", "NON REPORTING DAYS", sub_head)
                sheet.write("J3", "VOR date", sub_head)
                sheet.write("K3", "BER", sub_head)
                sheet.write("L3", "Recommended for scrap", sub_head)
                sheet.write("M3", "RAS passing", sub_head)
                sheet.write("N3", "Comments if any", sub_head)

                row = 3
                col = 0
                fleet_id = self.env['fleet.vehicle'].search([('category_id', '=', self.type.id)])
                count = 0
                for fleet in fleet_id:
                    count += 1
                    sheet.write(row, col, count, align_center)
                    fault_report = self.env['fault.fault'].search([('vehicle_id', '=', fleet.id)], limit=1,
                                                                  order="id desc")
                    vor = self.env['fleet.vehicle.state'].search([('is_vor', '=', True)])
                    deployed_at = self.env['journey.plan'].search([('selected_vehicle_ids', 'in', fleet.id)], limit=1,
                                                                  order='id desc')
                    if vor == fleet.state_id:
                        sheet.write(row, col + 1, fleet.license_plate or '', vor_align_center)
                        sheet.write(row, col + 2, fleet.model_id.name or '', vor_align_left)
                        sheet.write(row, col + 3, fleet.driver_id.name or 'NO DRIVER', vor_align_left)
                        sheet.write(row, col + 4, fleet.location or '', vor_align_left)
                        sheet.write(row, col + 5, fleet.state_id.name or '', vor_align_center)
                        sheet.write(row, col + 6, deployed_at.location_dest_id.name or '', vor_align_left)
                        sheet.write(row, col + 7, fault_report.activity or '', vor_align_left)
                        sheet.write(row, col + 8, '', vor_align_center)
                        vor_date = fault_report.date
                        if vor_date:
                            vor_date = vor_date.strftime('%d/%m/%Y')
                        sheet.write(row, col + 9, vor_date or '', vor_align_left)
                        sheet.write(row, col + 10, '', vor_align_center)
                        if fleet.is_scrap:
                            sheet.write(row, col + 11, "Yes", vor_align_center)
                        else:
                            sheet.write(row, col + 11, "No", vor_align_center)

                        sheet.write(row, col + 12, '', vor_align_center)
                        sheet.write(row, col + 13, '', vor_align_left)
                    else:
                        sheet.write(row, col + 1, fleet.license_plate or '', align_center)
                        sheet.write(row, col + 2, fleet.model_id.name or '', align_left)
                        sheet.write(row, col + 3, fleet.driver_id.name or 'NO DRIVER', align_left)
                        sheet.write(row, col + 4, fleet.location or '', align_left)
                        sheet.write(row, col + 5, fleet.state_id.name or '', align_center)
                        sheet.write(row, col + 6, deployed_at.location_dest_id.name or '', align_left)
                        sheet.write(row, col + 7, fault_report.activity or '', align_left)
                        sheet.write(row, col + 8, '', align_center)
                        vor_date = fault_report.date
                        if vor_date:
                            vor_date = vor_date.strftime('%d/%m/%Y')
                        sheet.write(row, col + 9, vor_date or '', align_center)
                        sheet.write(row, col + 10, '', align_center)
                        if fleet.is_scrap:
                            sheet.write(row, col + 11, "Yes", align_center)
                        else:
                            sheet.write(row, col + 11, "No", align_center)

                        sheet.write(row, col + 12, '', align_center)
                        sheet.write(row, col + 13, '', align_left)
                    row += 1
            else:
                sheet.set_row(0, 45)
                sheet.set_column(0, 0, 7)
                sheet.set_column(1, 1, 9)
                sheet.set_column(2, 2, 30)
                sheet.set_column(3, 3, 15)
                sheet.set_column(4, 4, 20)
                sheet.set_column(5, 5, 25)
                sheet.set_column(6, 6, 40)
                sheet.set_column(7, 7, 15)
                sheet.set_column(9, 9, 15)
                sheet.set_column(10, 10, 25)

                sheet.write("A1", "SL. No.", sub_head)
                sheet.write("B1", "Reg No", sub_head)
                sheet.write("C1", "Light Vehicles", sub_head)
                sheet.write("D1", "Model/Year", sub_head)
                sheet.write("E1", "TYPES", sub_head)
                sheet.write("F1", "Driver Name", sub_head)
                sheet.write("G1", "LOCATION/USAGE FOR", sub_head)
                sheet.write("H1", "VOR date", sub_head)
                sheet.write("I1", "BER", sub_head)
                sheet.write("J1", "Recommended for scrap", sub_head)
                sheet.write("K1", "REMARKS", sub_head)

                count = 0
                row = 1
                col = 0
                fleet_id = self.env['fleet.vehicle'].search([('category_id', '=', self.type.id)])
                for fleet in fleet_id:
                    count += 1
                    sheet.write(row, col, count, align_center)
                    fault_report = self.env['fault.fault'].search([('vehicle_id', '=', fleet.id)], limit=1,
                                                                  order="id desc")
                    sheet.write(row, col + 1, fleet.license_plate or '', align_center)
                    sheet.write(row, col + 2, fleet.model_id.name or '', align_left)
                    sheet.write(row, col + 3, fleet.model_year or '', align_center)
                    type = dict(fleet.fields_get(allfields=['vehicle_type'])['vehicle_type']['selection'])[
                        fleet.vehicle_type]
                    sheet.write(row, col + 4, type, align_center)
                    sheet.write(row, col + 5, fleet.driver_id.name or 'NO DRIVER', align_left)
                    sheet.write(row, col + 6, fleet.location or '', align_left)
                    vor_date = fault_report.date
                    if vor_date:
                        vor_date = vor_date.strftime('%d/%m/%Y')
                    sheet.write(row, col + 7, vor_date or '', align_center)
                    sheet.write(row, col + 8, '', align_left)

                    if fleet.is_scrap:
                        sheet.write(row, col + 9, "Yes", align_center)
                    else:
                        sheet.write(row, col + 9, "No", align_center)
                    sheet.write(row, col + 10, '', align_left)

    def print_xlsx(self):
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
        # report_type = dict(self.fields_get(allfields=['report_type'])['report_type']['selection'])[
        #     self.report_type]
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Vehicle Utilization  Report - %s' % self.type.name.capitalize()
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
