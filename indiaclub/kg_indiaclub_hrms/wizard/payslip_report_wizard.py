from collections import OrderedDict

from odoo import fields, models, api, _
from base64 import encodebytes
from datetime import datetime, timedelta
from io import BytesIO
from odoo.exceptions import ValidationError, UserError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class PayslipReportWizard(models.TransientModel):
    _name = "payslip.report.wizard"
    _description = "Payroll report"

    date_from = fields.Date()
    date_to = fields.Date()
    actual_deduction = fields.Boolean('Actual')
    expact_wiz = fields.Boolean('Expact')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_sif_xlsx(self):

        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

        if self.date_from and self.date_to:
            if self.date_from.month != self.date_to.month:
                raise UserError(_('The Payslip of the same month will be printed'))

        """ button action to print xlsx report of non UAE customers"""

        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.get_xlsx_report(workbook, data)
        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'PaySlip Report'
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

    def get_xlsx_report(self, workbook, data):
        """ To get the payroll excel report data """
        from_date = self.date_from
        to_date = self.date_to

        cell_format = workbook.add_format({'font_size': '12px', 'align': 'center'})
        header_row_style = workbook.add_format({'bold': True, 'align': 'center', 'border': True})
        sheet = workbook.add_worksheet()
        head = workbook.add_format({'align': 'center', 'bold': True, 'font_size': '13px'})
        txt = workbook.add_format({'font_size': '10px', 'align': 'left'})
        date_style = workbook.add_format(
            {'text_wrap': True, 'font_size': '10px', 'num_format': 'dd-mm-yyyy', 'align': 'left'})
        amt = workbook.add_format({'font_size': '10px', 'align': 'right'})
        sl_no = workbook.add_format({'font_size': '10px', 'align': 'center'})
        bold = workbook.add_format({'bold': True, 'font_size': '8px', 'align': 'center'})
        bold_total = workbook.add_format({'bold': True, 'font_size': '10px', 'align': 'center'})
        bold_total_amount = workbook.add_format({'bold': True, 'font_size': '10px', 'align': 'right'})

        row = 0
        col = 0
        payslip_obj = self.env['hr.payslip'].search(
            [('date_from', '>=', self.date_from), ('date_to', '<=', self.date_to), ('state', 'in', ['done','paid'])]
        )
        payslip_lines = payslip_obj.mapped('line_ids')
        allowances = payslip_lines.filtered(lambda l: l.category_id.code == 'ALW').mapped('name')
        deductions = payslip_lines.filtered(lambda l: l.category_id.code == 'DED').mapped('name')
        basic = payslip_lines.filtered(lambda l: l.category_id.code == 'BASIC').mapped('name')
        unique_basic = list(OrderedDict.fromkeys(basic))
        unique_allowances = list(OrderedDict.fromkeys(allowances))
        unique_deductions = list(OrderedDict.fromkeys(deductions))

        # Header
        sheet.merge_range(row, col, row + 1,
                          col + len(unique_basic) + len(unique_allowances) + len(unique_deductions) + 7,
                          'Payroll Report', head)
        sheet.merge_range(row + 2, col, row + 2, col + 2, 'Date Range:', bold)
        sheet.merge_range(row + 2, col + 3, row + 2, col + 5,
                          '%s - %s ' % (self.date_from.strftime('%d-%m-%Y'), self.date_to.strftime('%d-%m-%Y')),
                          date_style)
        sheet.set_column(row, col, 8)
        sheet.set_column(row + 1, col + 1, 20)
        sheet.set_column(row + 2, col + 2, 15)
        sheet.set_column(row + 3, col + 3, 20)
        sheet.set_row(row + 2, 30)
        sheet.set_row(row + 3, 30)
        sheet.write(row + 3, col, 'SL. No.', bold)
        sheet.write(row + 3, col + 1, 'Dept', bold)
        sheet.write(row + 3, col + 2, 'Emp.No', bold)
        sheet.write(row + 3, col + 3, 'Staff Name', bold)
        sheet.write(row + 3, col + 4, 'Position', bold)
        sheet.write(row + 3, col + 5, 'Salary Days', bold)
        sheet.set_column(row + 4, col + 4, 25)
        sheet.set_column(row + 5, col + 5, 10)

        col_offset = 6
        for basic_name in unique_basic:
            sheet.write(row + 3, col_offset, basic_name, bold)
            col_offset += 1
        for alw in unique_allowances:
            sheet.write(row + 3, col_offset, alw, bold)
            col_offset += 1
        sheet.write(row + 3, col_offset, 'Gross', bold)
        col_offset += 1
        for ded in unique_deductions:
            sheet.write(row + 3, col_offset, ded, bold)
            col_offset += 1
        sheet.write(row + 3, col_offset, 'Net Salary', bold)

        for i in range(col_offset):
            sheet.set_column(i, i, 15)

        # Gather data
        data_list = []
        for paysl in payslip_obj:
            basic_amount = 0
            data_entry = {
                'department': paysl.employee_id.department_id.name or '',
                'emp_no': paysl.employee_id.registration_number or '',
                'staff_name': paysl.employee_id.name,
                'position': paysl.employee_id.job_id.name or '',
                'salary_days': 30,
                'basic': [],
                'allowances': [],
                'deductions': [],
                'gross': 0,
                'net_salary': 0
            }
            for basic_name in unique_basic:
                basic = sum(paysl.line_ids.filtered(lambda x: x.name == str(basic_name)).mapped('total'))
                data_entry['basic'].append(basic or '0')
                basic_amount += basic
            data_entry['gross'] = basic_amount

            for alw_name in unique_allowances:
                alw = sum(paysl.line_ids.filtered(lambda x: x.name == alw_name).mapped('total'))
                data_entry['allowances'].append(alw or '0')
                data_entry['gross'] += alw

            ded_amt = 0
            for ded_name in unique_deductions:
                ded = sum(paysl.line_ids.filtered(lambda x: x.name == ded_name).mapped('total'))
                ded_amt += ded
                data_entry['deductions'].append(ded or '0')

            net_sal = paysl.line_ids.filtered(lambda x: x.category_id.code == 'NET').mapped('amount')
            sal = ' '.join(map(lambda x: '{:.0f}'.format(x), net_sal))
            data_entry['net_salary'] = sal or '0'
            data_list.append(data_entry)

        # Sort data by employee registration number (emp_no)
        data_list.sort(key=lambda x: x['emp_no'])
        count = 1
        row = 4
        total_amount = 0
        for data_entry in data_list:
            col = 0
            sheet.write(row, col, count, sl_no)
            sheet.write(row, col + 1, data_entry['department'], txt)
            sheet.write(row, col + 2, data_entry['emp_no'], txt)
            sheet.write(row, col + 3, data_entry['staff_name'], txt)
            sheet.write(row, col + 4, data_entry['position'], txt)
            sheet.write(row, col + 5, data_entry['salary_days'], txt)
            col_offset = 6
            for basic in data_entry['basic']:
                sheet.write(row, col_offset, basic, amt)
                col_offset += 1
            for allowance in data_entry['allowances']:
                sheet.write(row, col_offset, allowance, amt)
                col_offset += 1
            sheet.write(row, col_offset, data_entry['gross'], amt)
            col_offset += 1
            for deduction in data_entry['deductions']:
                sheet.write(row, col_offset, deduction, amt)
                col_offset += 1
            sheet.write(row, col_offset, data_entry['net_salary'], amt)
            total_amount += float(data_entry['net_salary'] or 0)
            row += 1
            count += 1

        hr_uu = int(self.env['ir.config_parameter'].sudo().get_param('kg_hr.hr'))
        ceo_uu = int(self.env['ir.config_parameter'].sudo().get_param('kg_hr.ceo'))
        finance_uu = int(self.env['ir.config_parameter'].sudo().get_param('kg_hr.finance'))

        hr = self.env['hr.employee'].browse(hr_uu)
        ceo = self.env['hr.employee'].browse(ceo_uu)
        finance = self.env['hr.employee'].browse(finance_uu)

        sheet.write(row + 1, col_offset - len(unique_deductions) - 1, 'TOTAL AMOUNT', bold_total)
        sheet.write(row + 1, col_offset - len(unique_deductions), total_amount, bold_total_amount)
        sheet.write('A' + str(row + 3), 'PREPARED BY', bold_total)
        sheet.write('A' + str(row + 4), self.env.user.name, txt)
        sheet.write('D' + str(row + 3), 'HR', bold_total)
        sheet.write('D' + str(row + 4), hr.name or '', txt)
        sheet.write('G' + str(row + 3), 'FINANCE', bold_total)
        sheet.write('G' + str(row + 4), finance.name or '', txt)
        sheet.write('J' + str(row + 3), 'CEO', bold_total)
        sheet.write('J' + str(row + 4), ceo.name or '', txt)
        workbook.close()
