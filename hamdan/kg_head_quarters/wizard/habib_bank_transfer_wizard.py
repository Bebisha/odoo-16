from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from odoo import models, fields, api

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HabibBankTransferWizard(models.Model):
    _name = "habib.bank.transfer.wizard"
    _description = "Habib Bank Transfer SIF Wizard"

    #
    @api.model
    def year_selection(self):
        year = 2020
        year_list = []
        while year != 3000:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))
    current_month = fields.Selection([
        ('1', 'January'),
        ('2', 'February'),
        ('3', 'March'),
        ('4', 'April'),
        ('5', 'May'),
        ('6', 'June'),
        ('7', 'July'),
        ('8', 'August'),
        ('9', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December')], string='Month', required=True, default=str(datetime.now().month))
    company_id = fields.Many2one('res.company', string='Company', required=True, readonly=True,
                                 default=lambda self: self.env.company)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    #
    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Bank Transfer SIF(Bank Habib)')
        right_align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'right', 'valign': 'vcenter'})
        left_align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'left', 'valign': 'vcenter'})
        bold = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'left', 'valign': 'vcenter', 'bold': True})

        sheet.set_column(0, 0, 10)
        sheet.set_column(1, 1, 18)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 18)
        sheet.set_column(4, 4, 18)
        sheet.set_column(5, 5, 15)
        sheet.set_column(6, 6, 15)
        sheet.set_column(7, 7, 15)
        sheet.set_column(8, 8, 15)
        sheet.set_column(9, 9, 10)
        sheet.set_column(10, 10, 10)
        sheet.set_column(11, 11, 10)
        sheet.set_column(12, 12, 10)
        sheet.set_column(13, 13, 10)
        sheet.set_row(2, 25)

        sheet.write('A1', 'Employer CR', bold)
        sheet.write('B1', 'Payer CR', bold)
        sheet.write('C1', 'Payer Bank Short Name', bold)
        sheet.write('D1', 'Payer Acct No.', bold)
        sheet.write('E1', 'Salary Year', bold)
        sheet.write('F1', 'Salary Month', bold)
        sheet.write('G1', 'Total Salaries', bold)
        sheet.write('H1', 'Number of Records', bold)
        sheet.write('I1', 'Payment Type', bold)

        company_id = data['form']['company_id'][0]
        current_month = data['form']['current_month']
        company = self.env['res.company'].search([('id', '=', company_id)])
        for value, label_text in self._fields['current_month'].selection:
            if value == current_month:
                label = label_text
                for bank in company.bank_ids:
                    if bank.is_habib:
                        sheet.write('C2', bank.bank_id.bic, left_align)
                        sheet.write('D2', bank.acc_number, left_align)

                employees = self.env['hr.employee'].search([])
                salary = 0
                index = 1
                row = 3
                col = 0
                employee_data = {}  # Dictionary to store consolidated data for each employee
                for emp in employees:
                    payslips = self.env['hr.payslip'].search(
                        [('state', '=', 'done'), ('employee_id', '=', emp.id)])

                    for payslip in payslips:
                        if payslip.payslip_run_id.name == label:

                            if emp.id not in employee_data:
                                employee_data[emp.id] = {
                                    'employee_type': emp.employee_type,
                                    'barcode': emp.barcode,
                                    'name': emp.name,
                                    'bank_name': emp.bank_account_id.bank_id.name if emp.bank_account_id else '',
                                    'acc_number': emp.bank_account_id.acc_number if emp.bank_account_id else '',
                                    'wage_type': 'M' if payslip.contract_id.wage_type == 'monthly' else 'D',
                                    'attendance_days': 0,
                                    'extra_hours': 0,
                                    'basic': 0,
                                    'extra_income': 0,
                                    'deduction': 0,
                                    'social_security_deduction': 0,
                                    'net_salary': 0,
                                    'note': '',
                                }

                            # Update values for each employee
                            employee_data[emp.id]['attendance_days'] += sum(
                                rec.number_of_days for rec in payslip.worked_days_line_ids if
                                rec.work_entry_type_id.name == 'Attendance')

                            extra_hour = 0
                            attendance = self.env['hr.attendance'].search(
                                [('employee_id', '=', emp.id)])

                            for att in attendance:
                                attendance_month = att.check_in.date().month
                                if attendance_month == int(current_month):
                                    if emp.resource_calendar_id.hours_per_day < att.worked_hours:
                                        worked_hours = att.worked_hours - emp.resource_calendar_id.hours_per_day
                                        extra_hour += worked_hours

                            employee_data[emp.id]['extra_hours'] += extra_hour

                            # Accumulate values for each employee
                            basic = 0
                            extra_income = 0
                            social_security_deduction = 0
                            deduction = 0
                            net = 0

                            for line in payslip.line_ids:
                                if line.category_id.name == 'Basic':
                                    basic += line.total
                                if line.salary_rule_id.reporting_purpose == 'Extra Income':
                                    extra_income += line.total
                                if line.category_id.name == 'Deduction':
                                    deduction += line.total
                                if line.salary_rule_id.reporting_purpose == 'Social Security Deduction':
                                    social_security_deduction += line.total
                                if line.category_id.name == 'Net':
                                    net += line.total

                            employee_data[emp.id]['basic'] += basic
                            employee_data[emp.id]['extra_income'] += extra_income
                            employee_data[emp.id]['deduction'] += deduction
                            employee_data[emp.id]['social_security_deduction'] += social_security_deduction
                            employee_data[emp.id]['net_salary'] += net
                            salary += net

                # Now, you can iterate over the consolidated data and write it to the Excel sheet
                for emp_id, emp_data in employee_data.items():
                    # Write the consolidated data to the Excel sheet
                    sheet.write(row, col, index, right_align)
                    sheet.write(row, col + 1, emp_data['employee_type'], left_align)
                    sheet.write(row, col + 2, emp_data['barcode'], right_align)
                    sheet.write(row, col + 3, emp_data['name'], left_align)
                    sheet.write(row, col + 4, emp_data['bank_name'], left_align)
                    sheet.write(row, col + 5, emp_data['acc_number'], left_align)
                    sheet.write(row, col + 6, emp_data['wage_type'], left_align)
                    sheet.write(row, col + 7, emp_data['attendance_days'], right_align)
                    sheet.write(row, col + 8, '{:.2f}'.format(emp_data['extra_hours']), right_align)
                    sheet.write(row, col + 9, '{:.3f}'.format(emp_data['basic']), right_align)
                    sheet.write(row, col + 10, '{:.3f}'.format(emp_data['extra_income']), right_align)
                    sheet.write(row, col + 11, '{:.3f}'.format(emp_data['deduction']), right_align)
                    sheet.write(row, col + 12, '{:.3f}'.format(emp_data['social_security_deduction']), right_align)
                    sheet.write(row, col + 13, '{:.3f}'.format(emp_data['net_salary']), right_align)
                    sheet.write(row, col + 14, emp_data['note'], right_align)

                    row += 1
                    index += 1

                sheet.write('A2', company.company_registry, right_align)
                sheet.write('B2', company.company_registry, right_align)
                sheet.write('E2', data['form']['year'], right_align)
                sheet.write('F2', data['form']['current_month'], left_align)
                sheet.write('G2', '{:.3f}'.format(salary), right_align)
                sheet.write('H2', len(employee_data), right_align)
                sheet.write('I2', 'Salary', left_align)

        sheet.write('A3', 'Reference Number', bold)
        sheet.write('B3', 'Employee ID Type', bold)
        sheet.write('C3', 'Employee ID', bold)
        sheet.write('D3', 'Employee Name', bold)
        sheet.write('E3', 'Employee Bank Code', bold)
        sheet.write('F3', 'Employee Account Number', bold)
        sheet.write('G3', 'Salary Frequency', bold)
        sheet.write('H3', 'Number of Working days', bold)
        sheet.write('I3', 'Extra hours', bold)
        sheet.write('J3', 'Basic Salary', bold)
        sheet.write('K3', 'Extra income', bold)
        sheet.write('L3', 'Deductions', bold)
        sheet.write('M3', 'Social Security Deductions', bold)
        sheet.write('N3', 'Net Salary', bold)
        sheet.write('O3', 'Notes / Comments', bold)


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
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Bank Transfer SIF(Bank Habib) Report'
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


class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    reporting_purpose = fields.Selection(
        selection=[
            ('Social Security Deduction', 'Social Security Deduction'),
            ('Extra Income', 'Extra Income'),
        ],
        string="Reporting Purpose", help="For reporting purpose",
    )
