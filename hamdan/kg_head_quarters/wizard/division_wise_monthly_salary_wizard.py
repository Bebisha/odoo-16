# import datetime
from datetime import datetime, date
import datetime as dt

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes
from base64 import encodebytes
from io import BytesIO

import xlsxwriter
from odoo import models, fields, api


class DivisionWiseMonthlySalaryWizard(models.TransientModel):
    _name = "division.wise.monthly.salary.wizard"

    date = fields.Date(string="Date", required=True)
    company_ids = fields.Many2many('res.company', string="Company",
                                   required=True, default=lambda self: self._default_companies())
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Division Wise Monthly Salary')

        decimal_places = self.env.company.currency_id.decimal_places
        num_format_str = '0.' + '0' * decimal_places

        sub_heading = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 9, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        align_center = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        right_align = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': '#FFFFFF',
            'num_format': num_format_str,
        })
        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'text_wrap': True,
            'bg_color': '#F0F0F0',
        })

        company_head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 15,
            'valign': 'vcenter',
            'font_color': '#000000',
            'bg_color': '#FFFFFF'
        })
        center_align_num_format = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': '#FFFFFF',
            'num_format': num_format_str,
            'bold': True,
        })

        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 3)
        month = str(self.date)
        month = datetime.strptime(month, '%Y-%m-%d').month
        month_name = datetime.strptime(str(month), '%m').strftime('%B')
        date = self.date
        year = date.year
        month = date.month
        payslips = self.env['hr.payslip'].sudo().search([('state', 'in', ['done', 'paid']),
                                                         ('date_from', '>=', datetime(year, month, 1)),
                                                         ('date_from', '<',
                                                          datetime(year, month + 1, 1) if month < 12 else datetime(
                                                              year + 1, 1, 1))
                                                         ])
        if payslips:
            sheet.set_row(4,25)
            sheet.set_row(5,25)
            sheet.set_column(6,11,10)
            sheet.merge_range('B4:B5', "SL No", heading)
            sheet.merge_range('C4:D5', "DIVISION", heading)
            sheet.merge_range(3, 4,4, 4, "Omanis", heading)
            sheet.merge_range(3, 5,4, 5, "Expats", heading)
            sheet.merge_range(3, 6,4, 6, "Total Payroll Strength", heading)
            sheet.merge_range(3, 7,4, 7, "Total Over Time Hours", heading)
            sheet.merge_range(3, 8,4, 8, "Total Basic", heading)
            sheet.merge_range(3, 9,4, 9, "Total Allowance", heading)
            sheet.merge_range(3, 10,4, 10, "Total Over Time Amount", heading)
            sheet.merge_range(3, 11,4, 11, "Total Deduction", heading)
            sheet.merge_range(3, 12,4, 12, "Net Pay", heading)
            sl_no = 1
            col = 1
            row = 5
            total_omani = 0
            total_expat = 0
            total_payroll = 0
            total_ot_hrs = 0
            total_basic = 0
            total_alw = 0
            total_ot_amt = 0
            total_ded = 0
            total_net = 0
            for company in self.company_ids:
                extra_hours_objs = self.env['overtime.request'].sudo().search(
                    [('state', '=', 'approve'),
                     ('ot_batch_id.company_id', '=', company.id)])
                current_period_ot = extra_hours_objs.filtered(
                    lambda x: x.effective_date.month == int(self.date.month) and x.effective_date.year == int(
                        self.date.year))
                total_overtime_hours = sum(current_period_ot.mapped('hours_worked')) if current_period_ot else 0
                total_overtime_amt = sum(current_period_ot.mapped('amount')) if current_period_ot else 0
                emp_count = payslips.filtered(lambda x: x.company_id == company)
                basic_total = sum(emp_count.mapped('line_ids').filtered(lambda x:x.salary_rule_id.category_id.code == 'BASIC').mapped('total'))
                alw_total = sum(emp_count.mapped('line_ids').filtered(lambda x:x.salary_rule_id.category_id.code == 'ALW').mapped('total'))
                ded_total = sum(emp_count.mapped('line_ids').filtered(lambda x:x.salary_rule_id.category_id.code == 'DED').mapped('total'))
                net_wage = sum(emp_count.mapped('net_wage'))
                omani_emp_count = payslips.filtered(
                    lambda x: x.employee_id.country_id.code == 'OM' and x.company_id == company)
                expat_emp_count = payslips.filtered(
                    lambda x: x.employee_id.country_id.code != 'OM' and x.company_id == company)

                sheet.set_row(row, 22)
                sheet.write(row, col, sl_no, align_center)
                sheet.merge_range(row, col + 1, row, col + 2, company.name, align_center)
                sheet.write(row, col + 3, len(omani_emp_count), align_center)
                sheet.write(row, col + 4, len(expat_emp_count), align_center)
                sheet.write(row, col + 5, len(emp_count), align_center)
                sheet.write(row, col + 6, total_overtime_hours, align_center)
                sheet.write(row, col + 7, basic_total, right_align)
                sheet.write(row, col + 8, alw_total, right_align)
                sheet.write(row, col + 9, total_overtime_amt, right_align)
                sheet.write(row, col + 10, ded_total, right_align)
                sheet.write(row, col + 11, net_wage, right_align)
                current_col = 12
                total_omani += len(omani_emp_count)
                total_expat += len(expat_emp_count)
                total_payroll += len(emp_count)
                total_ot_hrs += total_overtime_hours
                total_basic += basic_total
                total_alw += alw_total
                total_ot_amt += total_overtime_amt
                total_ded += ded_total
                total_net += net_wage
                row += 1
                sl_no += 1
            sheet.merge_range(0, 1, 2, current_col, "DIVISION WISE MONTHLY PAYROLL REPORT %s-%s" % (month_name, str(year)), company_head)
            sheet.merge_range(row, 1, row, 3, "Total", sub_heading)
            sheet.write(row, 4, total_omani, sub_heading)
            sheet.write(row, 5, total_expat, sub_heading)
            sheet.write(row, 6, total_payroll, sub_heading)
            sheet.write(row, 7, total_ot_hrs, sub_heading)
            sheet.write(row, 8, total_basic, center_align_num_format)
            sheet.write(row, 9, total_alw, center_align_num_format)
            sheet.write(row, 10, total_ot_amt, center_align_num_format)
            sheet.write(row, 11, total_ded, center_align_num_format)
            sheet.write(row, 12, total_net, center_align_num_format)
        else:
            sheet.merge_range(2, 1, 4, 15, "No payslips found for the selected date", sub_heading)

    def division_wise_monthly_salary_xlsx_report(self):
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
        report_name = 'Division Wise Monthly Salary'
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

    def _default_companies(self):
        companies = self.env['res.company'].search([])
        return [(6, 0, companies.ids)]
