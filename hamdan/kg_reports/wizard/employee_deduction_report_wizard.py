import base64
import io

import xlsxwriter
from datetime import datetime
from odoo import fields, models, api, _
from io import BytesIO

from odoo.exceptions import ValidationError

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class NetBalanceAgeingReport(models.TransientModel):
    _name = 'employee.deduction.report.wizard'

    # Report is not completed, need to get clarfication from client

    employee_id = fields.Many2one('hr.employee', string="Partner")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_employee_deduction_details(self):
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
        report_name = 'Deduction Details'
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

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet("Employee Deduction Details")
        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 2, 7)
        sheet.set_column(3, 3, 22)
        sheet.set_column(4, 9, 13)
        sheet.set_row(9, 18)
        sheet.set_row(5, 25)
        date_style = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'num_format': 'dd-mm-yyyy', 'border': 1})
        brdrlss_date_style = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'num_format': 'dd-mm-yyyy', 'bold': True})
        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'vcenter', 'align': 'center', 'border': 1, 'bold': True,
             'text_wrap': True})
        border_less_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'vcenter', 'align': 'center', 'bold': True, 'text_wrap': True})
        head = workbook.add_format({'align': 'center', 'bold': True, 'font_size': '15px', 'font_color': 'black'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'border': 1, })
        cursive = workbook.add_format({'font_name': 'cursive', 'align': 'center', 'font_size': '20px'})
        sheet.merge_range('B4:I5', 'Human Resource & Personnel Department', head)
        sheet.merge_range('B6:I7', 'Engage,Inspire & Innovate', cursive)
        product_image = io.BytesIO(base64.b64decode(self.company_id.logo))
        sheet.insert_image(1, 2, "image.png", {'image_data': product_image, 'x_scale': 0.6, 'y_scale': 0.8})
        sheet.merge_range('E10:G10', self.env.company.name, border_less_heading)
        sheet.write(10, 2, 'Loan Type : ', border_less_heading)
        sheet.write(10, 1, 'Sl.No', heading)
        sheet.write(10, 2, 'Emp code', heading)
        sheet.write(10, 3, 'Emp Name', heading)
        sheet.write(10, 4, 'GSM', heading)
        sheet.write(10, 5, 'Air fare', heading)
        sheet.write(10, 6, 'Fine & Penalty.', heading)
        sheet.write(10, 7, 'Cash Shortage', heading)
        sheet.write(10, 8, 'Other Expenses', heading)
        sheet.write(10, 9, 'Total', heading)
        row = 10
        sl_no = 0
        domain = [('company_id', '=', self.env.company.id)]
        if self.employee_id:
            domain.append(('id', '=', self.employee_id.id))
        employees = self.env['hr.employee'].search(domain)
        gsm_total = 0
        air_fare_total = 0

        for emp in employees:
            sl_no += 1
            row += 1
            sheet.write(row, 1, sl_no, txt)
            sheet.write(row, 2, emp.trading_code, txt)
            sheet.write(row, 3, emp.name, txt)

            gsm_val = self.env['gsm.details.line'].search([('employee_id', '=', emp.id)])
            gsm_amount = 0
            for gsm in gsm_val:
                gsm_amount += gsm.amount
            sheet.write(row, 4, gsm_amount, txt)
            gsm_total += gsm_amount
            flight_tickets = self.env['flight.ticket'].search([('passenger_name', '=', emp.related_partner_id.id)])
            flight_ticket_amt = 0
            for ticket in flight_tickets:
                flight_ticket_amt += ticket.price
            sheet.write(row, 5, flight_ticket_amt, txt)
            air_fare_total += flight_ticket_amt

        sheet.merge_range(row+1, 1, row+1, 3, "Total", txt)
        sheet.write(row+1, 4, gsm_total, txt)
        sheet.write(row+1, 5, air_fare_total, txt)

        workbook.close()
