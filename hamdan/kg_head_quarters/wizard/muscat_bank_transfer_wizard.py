from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from odoo import models, fields, api
from collections import defaultdict

from odoo.tools.populate import compute

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class MuscatBankTransferWizard(models.Model):
    _name = "muscat.bank.transfer.wizard"
    _description = "Muscat Bank Transfer SIF Wizard"

    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    # available_bank_ids = fields.Many2many('res.bank', compute='_compute_available_bank_ids')
    available_res_partner_bank_ids = fields.Many2many('res.partner.bank', compute='_compute_res_partner_bank_ids')
    bank_id = fields.Many2one('res.partner.bank', 'Bank', required=True)
    date_from = fields.Date(string="From Date", required=True)
    date_to = fields.Date(string="To Date", required=True)

    @api.depends('company_id')
    def _compute_res_partner_bank_ids(self):
        self.available_res_partner_bank_ids = self.company_id.partner_id.bank_ids.ids

    #
    def generate_xlsx_report(self, workbook, data=None, objs=None):
        decimal = self.company_id.currency_id.decimal_places
        sheet = workbook.add_worksheet('Bank Transfer SIF(Bank Muscat)')
        right_align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'right', 'valign': 'vcenter'})
        left_align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'left', 'valign': 'vcenter'})
        center_align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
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

        sheet.write('A1', 'Employer ID', left_align)
        sheet.write('B1', 'Payer ID', left_align)
        sheet.write('C1', 'Payer Bank Short Name', left_align)
        sheet.write('D1', 'Payer Acct No.', left_align)
        sheet.write('E1', 'Date From', left_align)
        sheet.write('F1', 'Date End', left_align)
        sheet.write('G1', 'Total Salaries', left_align)
        sheet.write('H1', 'Number of Records', left_align)
        sheet.write('I1', 'Payment Type', left_align)

        company_id = data['form']['company_id'][0]
        company = self.env['res.company'].browse(company_id)
        sheet.write('C2', self.bank_id.bank_id.bic if self.bank_id.bank_id.bic else '', left_align)
        sheet.write('D2', self.bank_id.acc_number if self.bank_id.acc_number else '', left_align)
        salary = 0
        index = 1
        row = 3
        col = 0
        employee_data = {}
        payslips = self.env['hr.payslip'].sudo().search(
            [ ('state', '=', ['done', 'paid']),
             ('company_id', '=', self.company_id.id),
             ('date_from', '>=', self.date_from), ('date_to', '<=', self.date_to)])
        for payslip in payslips:
            decimal = payslip.currency_id.decimal_places
            emp = payslip.employee_id
            if emp.id not in employee_data:
                employee_data[emp.id] = {
                    'employee_type': 'C',
                    'barcode': emp.identification_id if emp.identification_id else '',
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
            # employee_data[emp.id]['attendance_days'] += sum(
            #     rec.number_of_days for rec in payslip.worked_days_line_ids if
            #     rec.work_entry_type_id == self.env.ref('hr_work_entry.work_entry_type_attendance'))
            employee_data[emp.id]['attendance_days'] += payslip.duration

            extra_hours_objs = self.env['overtime.request'].sudo().search(
                [('employee_id', '=', emp.id), ('state', '=', 'approve'),
                 ('ot_batch_id.company_id', '=', self.company_id.id), ])
            current_period_ot = extra_hours_objs.filtered(
                lambda x: x.effective_date.month == int(self.date_to.month) and x.effective_date.year == int(
                    self.date_to.year))
            extra_hour = sum(current_period_ot.mapped('hours_worked')) if current_period_ot else 0
            employee_data[emp.id]['extra_hours'] += extra_hour

            # Accumulate values for each employee
            basic = 0
            extra_income = 0
            social_security_deduction = 0
            deduction = 0
            net = 0

            for line in payslip.line_ids:
                if line.category_id.code == 'BASIC':
                    basic += line.total
                if line.category_id.code == 'ALW':
                    extra_income += line.total
                if line.category_id.code == 'DED' and not line.salary_rule_id.reporting_purpose == 'Social Security Deduction':
                    deduction += line.total
                if line.salary_rule_id.reporting_purpose == 'Social Security Deduction':
                    social_security_deduction += line.total
                if line.category_id.code == 'NET':
                    net += line.total

            employee_data[emp.id]['basic'] += basic
            employee_data[emp.id]['extra_income'] += extra_income
            employee_data[emp.id]['deduction'] += deduction
            employee_data[emp.id]['social_security_deduction'] += social_security_deduction
            employee_data[emp.id]['net_salary'] += net
            salary += net

        # Now, you can iterate over the consolidated data and write it to the Excel sheet
        for emp_id, emp_data in employee_data.items():
            sheet.write(row, col, index, center_align)
            sheet.write(row, col + 1, emp_data['employee_type'], left_align)
            sheet.write(row, col + 2, emp_data['barcode'], center_align)
            sheet.write(row, col + 3, emp_data['name'], left_align)
            sheet.write(row, col + 4, emp_data['bank_name'], left_align)
            sheet.write(row, col + 5, emp_data['acc_number'], left_align)
            sheet.write(row, col + 6, emp_data['wage_type'], center_align)
            sheet.write(row, col + 7, emp_data['attendance_days'], right_align)
            sheet.write(row, col + 8, '{:.2f}'.format(emp_data['extra_hours']), right_align)
            sheet.write(row, col + 9, '{:.{prec}f}'.format(emp_data['basic'], prec=decimal), right_align)
            sheet.write(row, col + 10, '{:.{prec}f}'.format(emp_data['extra_income'], prec=decimal), right_align)
            sheet.write(row, col + 11, '{:.{prec}f}'.format(emp_data['deduction'], prec=decimal), right_align)
            sheet.write(row, col + 12, '{:.{prec}f}'.format(emp_data['social_security_deduction'], prec=decimal),
                        right_align)
            sheet.write(row, col + 13, '{:.{prec}f}'.format(emp_data['net_salary'], prec=decimal), right_align)
            sheet.write(row, col + 14, emp_data['note'], right_align)
            sheet.set_column(col + 14, col + 14, 20)

            row += 1
            index += 1

        sheet.write('A2', company.vat if company.vat else '', left_align)
        sheet.write('B2', company.vat if company.vat else '', left_align)
        sheet.write('E2', data['form']['date_from'].strftime('%d-%m-%Y'), left_align)
        sheet.write('F2', data['form']['date_to'].strftime('%d-%m-%Y'), left_align)
        sheet.write('G2', '{:.{prec}f}'.format(salary, prec=decimal), right_align)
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
        sheet.write('O3', 'NOTES', bold)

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
        report_name = 'Bank Transfer SIF Report'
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


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    is_muscat = fields.Boolean('Muscat')
    is_habib = fields.Boolean('Habib')
