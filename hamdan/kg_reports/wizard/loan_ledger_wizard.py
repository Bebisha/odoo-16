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
    _name = 'loan.ledger.wizard'

    employee_id = fields.Many2one('hr.employee', string="Partner", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="company")
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_loan_ledger_details(self):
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
        report_name = 'Loan Summary'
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
        domain = [('state', '=', 'approve')]
        if self.employee_id:
            domain.append(('employee_id', '=', self.employee_id.id))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        if self.start_date:
            domain.append(('request_date', '>=', self.start_date))
        if self.end_date:
            domain.append(('request_date', '<=', self.end_date))
        loan_ledger = self.env['hr.loan'].search(domain, limit=1)

        if loan_ledger:
            sheet = workbook.add_worksheet("Age wise Net Balance Xlsx Report")
            sheet.set_column(0, 0, 3)
            sheet.set_column(1, 1, 7)
            sheet.set_column(2, 8, 15)
            sheet.set_row(9, 18)
            sheet.set_row(5, 25)
            sheet.set_row(7, 25)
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
            sheet.merge_range('B4:I5', 'Human Resource & personnel', head)
            sheet.merge_range('B6:I7', 'Engage,Inspire & Innovate', cursive)
            product_image = io.BytesIO(base64.b64decode(self.company_id.logo))
            sheet.insert_image(1, 2, "image.png", {'image_data': product_image, 'x_scale': 0.6, 'y_scale': 0.8})
            sheet.write(8, 2, 'Date From : ', border_less_heading)
            if self.start_date:
                sheet.write(8, 3, self.start_date, brdrlss_date_style)
            sheet.write(8, 5, 'Date To : ', border_less_heading)
            if self.end_date:
                sheet.write(8, 6, self.end_date, brdrlss_date_style)
            sheet.merge_range('C10:D10', 'Employee Code & Name :', border_less_heading)
            sheet.merge_range('E10:G10', self.employee_id.name, border_less_heading)
            sheet.write(10, 2, 'Loan Type : ', border_less_heading)
            sheet.write(10, 3, loan_ledger.loan_type_id.name, border_less_heading)
            sheet.write(12, 1, 'Sl.No', heading)
            sheet.write(12, 2, 'Loan Date', heading)
            sheet.write(12, 3, 'Trans. Date', heading)
            sheet.write(12, 4, 'Opening Bal', heading)
            sheet.write(12, 5, 'Payment', heading)
            sheet.write(12, 6, 'Recovery.', heading)
            sheet.write(12, 7, 'Closing Bal', heading)
            sheet.write(12, 8, 'Remarks', heading)
            row = 13
            sl_no = 1
            opening_balance = loan_ledger.loan_amount
            payment = opening_balance / loan_ledger.duration
            total_payment = 0
            closing_balance = 0
            for values in loan_ledger.loan_lines:
                sheet.write(row, 1, sl_no, txt)
                sheet.write(row, 2, loan_ledger.request_date or '', date_style)
                sheet.write(row, 3, values.date or '', date_style)
                sheet.write(row, 4, opening_balance or '', txt)
                sheet.write(row, 5, payment or '', txt)
                total_payment += payment
                recovery = opening_balance - payment
                sheet.write(row, 6, recovery, txt)
                closing_balance += payment
                sheet.write(row, 7, closing_balance, txt)
                sheet.write(row, 8, '', txt)
                opening_balance = recovery
                row += 1
                sl_no += 1
                sheet.write(row, 5, total_payment, txt)
                sheet.write(row, 6, recovery, txt)
        else:
            raise ValidationError(_('Not Found Any Approved Loan For ' + self.employee_id.name))

        workbook.close()
