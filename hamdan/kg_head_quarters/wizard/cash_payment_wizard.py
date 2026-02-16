# -*- coding: utf-8 -*-
from datetime import datetime, date
from datetime import date
from dateutil.relativedelta import relativedelta
from datetime import datetime, date

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes
from base64 import encodebytes
from io import BytesIO

import xlsxwriter

from odoo import models, fields, api


class CashPaymentWizard(models.TransientModel):
    _name = "cash.payment.wizard"

    date = fields.Date(string="Date", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="Company", required=True)
    department_ids = fields.Many2many('hr.department', string="Department")
    month_year = fields.Char(string='Month', compute='_compute_month_year')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.depends('date')
    def _compute_month_year(self):
        for record in self:
            if record.date:
                record.month_year = record.date.strftime('%B %Y')
            else:
                record.month_year = ''

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        month_year = self.month_year
        sheet = workbook.add_worksheet('Cash Payment')
        decimal_places = self.company_id.currency_id.decimal_places
        num_format_str = '0.' + '0' * decimal_places

        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        main_heading = workbook.add_format({
            'font_size': 18,
            'align': 'center',
            'valign': 'vcenter',
            'border': 0,
            'bold': True,
        })
        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
        })
        heading_num = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'num_format': num_format_str
        })
        heading_left = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'valign': 'vcenter',
            'border': 0,
            'bold': True,
        })
        center_align = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        right_align_bold = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': '#FFFFFF',
            'num_format': '0.000',
            'bold': True,
            'valign': 'vcenter',
        })
        heading_no_border = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 0,
            'bold': True,
        })

        sheet.set_column(0, 0, 1)
        sheet.set_column(1, 1, 6)
        sheet.set_column(2, 2, 10)
        sheet.set_column(3, 3, 55)
        sheet.set_column(4, 4, 13)
        sheet.set_column(5, 5, 15)
        sheet.set_column(6, 6, 2)
        sheet.set_row(1, 20)
        sheet.set_row(0, 20)
        sheet.set_row(2, 20)
        sheet.set_row(3, 20)
        sheet.set_row(5, 20)
        sheet.set_row(7, 20)
        sheet.merge_range('B1:F2', self.company_id.name, main_heading)
        sheet.merge_range('B3:F5', "Cash Payment Employee Details  for the month of : %s" % month_year, heading_left)
        row = 5
        col = 1
        report_date = fields.Date.to_date(self.date)
        decimal_places = self.company_id.currency_id.decimal_places
        end_of_month_date = report_date.replace(day=1) + relativedelta(months=1, days=-1)
        # payments = self.env['account.payment'].sudo().search([('company_id', '=', self.company_id.id),
        #                                                       ('state', '=', 'posted'),
        #                                                       ('journal_id.type', '=', 'cash'),
        #                                                       ('date', '>=', self.date.replace(day=1)),
        #                                                       ('date', '<=', end_of_month_date)])
        date = self.date
        year = date.year
        month = date.month
        payslips = self.env['hr.payslip'].sudo().search(
            [('company_id', '=', self.company_id.id), ('state', 'in', ['done', 'paid']),
             ('employee_id.salary_payment_mode', '=', 'cash'),
             ('date_from', '>=', datetime(year, month, 1)),
             ('date_from', '<',
              datetime(year, month + 1, 1) if month < 12 else datetime(
                  year + 1, 1, 1))
             ])
        employees = payslips.mapped('employee_id')
        departments = self.department_ids if self.department_ids else payslips.mapped('department_id')
        amount_total = 0
        for department in departments:
            employee = employees.filtered(lambda x: x.department_id == department)
            count = 1
            department_wise_total = 0

            sheet.merge_range(row, col, row+1, col + 4, "Department : " + department.name or '', heading_left)
            row += 2
            sheet.write(row, col, "S. NO", heading)
            sheet.write(row, col + 1, "Emp Code", heading)
            sheet.write(row, col + 2, "Emp. Name", heading)
            sheet.write(row, col + 3, "Amount RO", heading)
            sheet.write(row, col + 4, "Signature", heading)
            row += 1
            for emp in employee:
                payment = payslips.filtered(lambda x: x.employee_id == emp)
                if payment:
                    employee_name = emp.name
                    emp_code = emp.employee_code
                    amount = sum(payment.mapped('net_wage'))
                    sheet.write(row, col, count or '', center_align)
                    sheet.write(row, col + 1, emp_code or '', center_align)
                    sheet.write(row, col + 2, employee_name or '', left_align)
                    sheet.write(row, col + 3, '{:.{prec}f}'.format(amount, prec=decimal_places) or 0.00, center_align)
                    sheet.write(row, col + 4, '', center_align)
                    department_wise_total += amount
                    row += 1
                    count += 1
            sheet.merge_range(row, 1, row, 3, "Dept. Wise  Total ", right_align_bold)
            sheet.write(row, 4, department_wise_total, heading_num)
            sheet.write(row, 5, '', heading)
            row += 1
            amount_total += department_wise_total
        sheet.set_row(row-1, 20)
        sheet.merge_range(row , col, row+1 , col + 2, "Total ", right_align_bold)
        sheet.merge_range(row, col+3, row + 1, col + 3, amount_total or '', heading_num)
        sheet.merge_range(row, col+4, row + 1, col + 4, '', heading)
        # sheet.write(row, col + 4, '', heading)
        row+=1
        amount_words = self.env.company.currency_id.amount_to_text(amount_total)
        sheet.merge_range(row+1, col, row+3 , col + 4, amount_words + " Only", heading_no_border)
            # row += 4

    def print_xlsx_report_cash_payment(self):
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
        report_name = 'Cash Payment'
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
