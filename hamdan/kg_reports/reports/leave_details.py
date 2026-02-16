from base64 import encodebytes
from datetime import datetime
from io import BytesIO


from odoo import models, fields

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class LeaveDetails(models.TransientModel):
    _name = 'leave.details'
    _description = "Leave Details"

    # date_from = fields.Date(string="Date From", required=True)
    # date_to = fields.Date(string="Date To", required=True)
    leave_type = fields.Many2one('hr.leave.type', string='Leave Type')
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    #
    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Leave Details')
        heading = workbook.add_format(
            {'border': 2, 'bold': True, 'font_size': 16, 'valign': 'vcenter', 'align': 'center'})
        sub_heading = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        align = workbook.add_format({'border': 1, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})
        left_align = workbook.add_format({'border': 1, 'font_size': 10, 'valign': 'vcenter', 'align': 'left'})
        sheet.set_column(2, 2, 25)
        sheet.set_column(3, 3, 16)
        sheet.set_column(4, 4, 8)
        sheet.set_column(5, 5, 15)
        sheet.set_column(6, 6, 10)
        sheet.set_column(7, 7, 10)
        sheet.set_column(8, 8, 12)
        sheet.set_column(9, 9, 15)
        sheet.set_column(10, 10, 15)

        sheet.merge_range('A1:K2', "LEAVE DETAILS", heading)
        sheet.merge_range('A3:A4', "SL.NO.", sub_heading)
        sheet.merge_range('B3:B4', "EMP.NO.", sub_heading)
        sheet.merge_range('C3:C4', "EMPLOYEE NAME.", sub_heading)
        sheet.merge_range('D3:D4', "POSITION", sub_heading)
        sheet.merge_range('E3:E4', "DIVISION", sub_heading)
        sheet.merge_range('F3:F4', "TYPE OF LEAVE", sub_heading)
        sheet.merge_range('G3:I3', "LEAVE PERIOD", sub_heading)
        sheet.write('G4', "FROM", sub_heading)
        sheet.write('H4', "TO", sub_heading)
        sheet.write('I4', "NO. OF DAYS", sub_heading)
        sheet.merge_range('J3:J4', "Date of Rejoin", sub_heading)
        sheet.merge_range('K3:K4', "No. of days delayed", sub_heading)

        count = 1
        row = 4
        col = 0
        if self.leave_type:
            leave = self.env['hr.leave'].search(
                [('employee_company_id', '=', self.company_id.id), ('holiday_status_id', '=', self.leave_type.id)])
        else:
            leave = self.env['hr.leave'].search([('employee_company_id', '=', self.company_id.id)])
        for lv in leave:
            emp_no = lv.employee_id.barcode
            emp_name = lv.employee_id.name
            position = lv.employee_id.job_id.name
            division = lv.employee_company_id.name
            type_of_leave = lv.holiday_status_id.name
            date_from = lv.date_from.strftime("%d/%m/%Y")
            date_to = lv.date_to.strftime("%d/%m/%Y")
            # diff = (datetime.strptime(date_to, '%d/%m/%Y') -
            #         datetime.strptime(date_from, '%d/%m/%Y'))
            duration = lv.number_of_days_display
            rej = self.env['employee.duty.joining'].search([('leave_id', '=', lv.holiday_status_id.id),
                                                            ('company_id', '=', self.company_id.id),
                                                            ('employee_id', '=', lv.employee_id.id),
                                                            ('state', '=', 'approved'),
                                                            ('date', '>=', lv.date_to.date())], limit=1,
                                                           order="date asc")

            sheet.write(row, col, count, align)
            sheet.write(row, col + 1, emp_no or '', left_align)
            sheet.write(row, col + 2, emp_name, left_align)
            sheet.write(row, col + 3, position, left_align)
            sheet.write(row, col + 4, division or '', left_align)
            sheet.write(row, col + 5, type_of_leave, left_align)
            sheet.write(row, col + 6, date_from, align)
            sheet.write(row, col + 7, date_to, align)
            sheet.write(row, col + 8, duration, align)
            sheet.write(row, col + 9, rej.rejoin_date.strftime("%d/%m/%Y") if rej.rejoin_date else '', align)
            sheet.write(row, col + 10, rej.no_of_days_delay.strftime("%d/%m/%Y") if rej.no_of_days_delay else '', align)
            col = 0
            count += 1
            row += 1

    def print_ledger_xlsx(self):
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
        report_name = 'Leave Details'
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
