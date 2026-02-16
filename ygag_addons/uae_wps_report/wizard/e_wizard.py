from base64 import encodebytes
from datetime import datetime, date
from io import BytesIO

from odoo import models, fields, _, api
from odoo.exceptions import ValidationError, UserError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class Wizard(models.Model):
    _name = 'wps.wizard'

    report_file = fields.Char()
    name = fields.Char(string="File Name")
    args = []
    date = fields.Datetime()
    time = fields.Datetime()
    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string="End Date", required=True)
    days = fields.Integer(string="Days of Payment", readonly=True, store=True)
    salary_month = fields.Selection([('01', 'January'),
                                     ('02', 'February'),
                                     ('03', 'March'),
                                     ('04', 'April'),
                                     ('05', 'May'),
                                     ('06', 'June'),
                                     ('07', 'July'),
                                     ('08', 'August'),
                                     ('09', 'September'),
                                     ('10', 'October'),
                                     ('11', 'November'),
                                     ('12', 'December')
                                     ], string="Month of Salary", readonly=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('start_date', 'end_date')
    def on_date_change(self):
        if self.start_date and self.end_date:
            start = str(self.start_date).split('-')
            end = str(self.end_date).split('-')
            self.days = 1 + (date(year=int(end[0]), month=int(end[1]),
                                  day=int(end[2]))
                             - date(year=int(start[0]), month=int(start[1]),
                                    day=int(start[2]))).days
            if start[1] == end[1]:
                self.salary_month = start[1]

    def print_xlsx_format1(self):
        if self.start_date and self.end_date:
            start = str(self.start_date).split('-')
            end = str(self.end_date).split('-')
            if not start[1] == end[1]:
                raise UserError(_('The Dates Can of Same Month Only'))

        company = self.env['res.company']._company_default_get('wps.wizard')
        if not company.employer_id:
            raise UserError(_('Configure Your Company Employer ID'))
        if not company.mol_establishment_id:
            raise UserError(_('Configure Your Company MOL Establishment ID'))
        if not company.company_registry:
            raise UserError(_('Please Set Company Registry Number First'))


        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_modeaccount.movel': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report_format1(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'UAE WPS Report'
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

    def generate_xlsx_report_format1(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('UAE WPS Report')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})


        style_specifications_yellow = workbook.add_format()
        style_specifications_yellow.set_fg_color('#ffff94')
        style_specifications_yellow.set_font_name('Times New Roman')
        style_specifications_yellow.set_bold()
        style_specifications_yellow.set_text_wrap()
        style_specifications_yellow.set_align('left')
        style_specifications_yellow.set_border()

        sheet.set_column(0, 0, 20)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 45)
        sheet.set_column(4, 4, 50)
        sheet.set_column(5, 5, 18)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 25)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 45)
        sheet.set_column(10, 10, 20)
        sheet.set_column(11, 11, 25)
        sheet.set_column(12, 12, 45)
        sheet.set_column(13, 13, 30)
        sheet.set_column(14, 14, 18)
        sheet.set_column(15, 15, 20)
        sheet.set_column(16, 16, 20)
        sheet.set_column(17, 17, 30)
        sheet.set_column(18, 18, 20)
        sheet.set_column(19, 19, 45)

        sheet.write('A1', 'Debit Account No.', style_specifications_yellow)
        sheet.write('B1', 'Customer Reference No', style_specifications_yellow)
        sheet.write('C1', 'Transaction Type Code', style_specifications_yellow)
        sheet.write('D1', 'Beneficiary Name ', style_specifications_yellow)
        sheet.write('E1', 'Beneficiary Addr. Line 1', style_specifications_yellow)
        sheet.write('F1', 'Beneficiary Country', style_specifications_yellow)
        sheet.write('G1', 'Beneficiary Account No.', style_specifications_yellow)
        sheet.write('H1', 'Beneficiary Account Type', style_specifications_yellow)
        sheet.write('I1', 'Purpose Code', style_specifications_yellow)
        sheet.write('J1', 'Beneficiary Bank Swift Code', style_specifications_yellow)
        sheet.write('K1', 'Routing Code', style_specifications_yellow)
        sheet.write('L1', 'Beneficiary Bank Country', style_specifications_yellow)
        sheet.write('M1', 'Beneficiary Purpose Code', style_specifications_yellow)
        sheet.write('N1', 'Intermediatory Bank Swift Code', style_specifications_yellow)
        sheet.write('O1', 'Transaction Currency', style_specifications_yellow)
        sheet.write('P1', 'Transaction Amount', style_specifications_yellow)
        sheet.write('Q1', 'Purpose Of Payment', style_specifications_yellow)
        sheet.write('R1', 'Beneficiary E-mail Id', style_specifications_yellow)
        sheet.write('S1', 'Value Date', style_specifications_yellow)
        sheet.write('T1', 'Charge Type', style_specifications_yellow)

        slips_ids = self.env['hr.payslip'].search(['&',
                                                   ('date_from', '>=', self.start_date),
                                                   ('date_to', '<=', self.end_date),
                                                   ('state', 'not in', ('draft', 'cancel'))]).sorted('id')
        if slips_ids:
            row = 0
            col = 0
            for vals in slips_ids:
                debit_account_number = vals.company_id.partner_id.bank_ids[
                    0].acc_number if vals.company_id.partner_id.bank_ids else ''
                customer_ref = vals.employee_id.user_partner_id.name if vals.employee_id.user_partner_id.name else ''

                transaction_type_code = dict(
                    vals.employee_id.fields_get(allfields=['transaction_type_code'])['transaction_type_code'][
                        'selection'])[
                    vals.employee_id.transaction_type_code]

                beneficiary_name = vals.employee_id.name

                address = []
                street = vals.employee_id.address_id.street if vals.employee_id.address_id.street else ''
                street2 = vals.employee_id.address_id.street2 if vals.employee_id.address_id.street2 else ''
                city = vals.employee_id.address_id.city if vals.employee_id.address_id.city else ''
                state = vals.employee_id.address_id.state_id.name if vals.employee_id.address_id.state_id else ''
                for adds in street, street2, city, state:
                    address.append(adds)
                beneficiary_address = ' '.join([str(elem) for elem in address])

                beneficiary_country = vals.employee_id.address_id.country_id.code if vals.employee_id.address_id.country_id else ''
                beneficiary_acc_number = vals.employee_id.bank_account_id.acc_number if vals.employee_id.bank_account_id.acc_number else ' '
                beneficiary_acc_type = vals.employee_id.bank_account_id.acc_type if vals.employee_id.bank_account_id.acc_type else ''
                beneficiary_bank_swift_code = vals.employee_id.bank_account_id.bank_bic if vals.employee_id.bank_account_id.bank_bic else ''
                beneficiary_bank_routing_code = vals.employee_id.bank_account_id.aba_routing if vals.employee_id.bank_account_id.aba_routing else ''
                beneficiary_bank_country = vals.employee_id.bank_account_id.bank_id.country.code if vals.employee_id.bank_account_id.bank_id.country.code else ''

                transaction_currency = vals.currency_id.name if vals.currency_id.name else ''
                transaction_amount = vals.net_wage if vals.net_wage else ''

                beneficiary_email = vals.employee_id.work_email if vals.employee_id.work_email else ''

                sheet.write(row + 1, col, debit_account_number, align)
                sheet.write(row + 1, col + 1, customer_ref, align)
                sheet.write(row + 1, col + 2, transaction_type_code, align)
                sheet.write(row + 1, col + 3, beneficiary_name, align)
                sheet.write(row + 1, col + 4, beneficiary_address, align)
                sheet.write(row + 1, col + 5, beneficiary_country, align)
                sheet.write(row + 1, col + 6, beneficiary_acc_number, align)
                sheet.write(row + 1, col + 7, beneficiary_acc_type, align)
                sheet.write(row + 1, col + 8, '', align)
                sheet.write(row + 1, col + 9, beneficiary_bank_swift_code, align)
                sheet.write(row + 1, col + 10, beneficiary_bank_routing_code, align)
                sheet.write(row + 1, col + 11, beneficiary_bank_country, align)
                sheet.write(row + 1, col + 12, '', align)
                sheet.write(row + 1, col + 13, '', align)
                sheet.write(row + 1, col + 14, transaction_currency, align)
                sheet.write(row + 1, col + 15, transaction_amount, align)
                sheet.write(row + 1, col + 16, '', align)
                sheet.write(row + 1, col + 17, beneficiary_email, align)
                sheet.write(row + 1, col + 18, '', align)
                sheet.write(row + 1, col + 19, '', align)

                row += 1

        else:
            raise UserError(_('There is no payslips created for this month'))

    def print_xlsx_format2(self):
        if self.start_date and self.end_date:
            start = str(self.start_date).split('-')
            end = str(self.end_date).split('-')
            if not start[1] == end[1]:
                raise UserError(_('The Dates Can of Same Month Only'))

        company = self.env['res.company']._company_default_get('wps.wizard')
        if not company.employer_id:
            raise UserError(_('Configure Your Company Employer ID'))
        if not company.mol_establishment_id:
            raise UserError(_('Configure Your Company MOL Establishment ID'))
        if not company.company_registry:
            raise UserError(_('Please Set Company Registry Number First'))


        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_modeaccount.movel': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report_format2(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'UAE WPS Report'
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

    def generate_xlsx_report_format2(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('UAE WPS Report')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})

        style_specifications_white_center = workbook.add_format()
        style_specifications_white_center.set_fg_color('white')
        style_specifications_white_center.set_font_name('Times New Roman')
        style_specifications_white_center.set_bold()
        style_specifications_white_center.set_text_wrap()
        style_specifications_white_center.set_align('center')
        style_specifications_white_center.set_border()
        style_specifications_white_center.set_font_size("13")

        style_specifications_yellow = workbook.add_format()
        style_specifications_yellow.set_fg_color('#ffff94')
        style_specifications_yellow.set_font_name('Times New Roman')
        style_specifications_yellow.set_bold()
        style_specifications_yellow.set_text_wrap()
        style_specifications_yellow.set_align('left')
        style_specifications_yellow.set_border()

        sheet.set_column(0, 0, 25)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 20)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 18)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 25)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 20)
        sheet.set_column(10, 10, 20)
        sheet.set_column(11, 11, 25)
        sheet.set_column(12, 12, 45)
        sheet.set_column(13, 13, 30)
        sheet.set_column(14, 14, 18)
        sheet.set_column(15, 15, 20)
        sheet.set_column(16, 16, 20)
        sheet.set_column(17, 17, 30)
        sheet.set_column(18, 18, 20)
        sheet.set_column(19, 19, 45)

        count = 0
        slips_ids = self.env['hr.payslip'].search(['&',
                                                   ('date_from', '>=', self.start_date),
                                                   ('date_to', '<=', self.end_date),
                                                   ('state', 'not in', ('draft', 'cancel'))]).sorted('id')
        total_transaction = len(slips_ids)
        total_amount = sum(slips_ids.mapped('net_wage'))

        row = 0
        col = 0
        sheet.merge_range(row + 0, col, row, col + 10, 'Basic Information',
                          style_specifications_white_center)
        row = row + 1
        col = col
        header_row = row
        header_col = col
        sheet.write(header_row, header_col, 'Company Name', style_specifications_yellow)
        sheet.write(header_row, header_col + 1, 'Debit Account', style_specifications_yellow)
        sheet.write(header_row, header_col + 2, 'Value Date', style_specifications_yellow)
        sheet.write(header_row, header_col + 3, 'Total Transactions', style_specifications_yellow)
        sheet.write(header_row, header_col + 4, 'Total Amount', style_specifications_yellow)
        sheet.write(header_row, header_col + 5, 'Narrative', style_specifications_yellow)
        sheet.write(header_row, header_col + 6, 'File Name', style_specifications_yellow)
        sheet.write(header_row, header_col + 7, 'File Location', style_specifications_yellow)
        sheet.write(header_row, header_col + 8, 'Payment Category Code', style_specifications_yellow)
        sheet.write(header_row, header_col + 9, 'MOL Establishment ID', style_specifications_yellow)
        sheet.write(header_row, header_col + 10, 'Employee ID', style_specifications_yellow)

        sheet.write(row + 1, col, self.env.user.company_id.name, align)
        sheet.write(row + 1, col + 1, self.env.user.company_id.partner_id.bank_ids[0].acc_number, align)
        sheet.write(row + 1, col + 2, '', align)
        sheet.write(row + 1, col + 3, f"{total_transaction:.2f}", align)
        sheet.write(row + 1, col + 4, f"{total_amount:.2f}", align)
        sheet.write(row + 1, col + 5, '', align)
        sheet.write(row + 1, col + 6, '', align)
        sheet.write(row + 1, col + 7, '', align)
        sheet.write(row + 1, col + 8, '', align)
        sheet.write(row + 1, col + 9, self.env.user.company_id.mol_establishment_id, align)
        sheet.write(row + 1, col + 10, self.env.user.company_id.employer_id, align)

        row = row + 3
        col = col
        sheet.merge_range(row + 0, col, row, col + 11, 'Payment Information',
                          style_specifications_white_center)

        rule_id = self.env['hr.salary.rule'].search([]).sorted('id')
        list_rules = rule_id.mapped('name')

        row = row + 1
        col = col
        header_row = row
        header_col = col
        sheet.write(header_row, header_col, 'Employee ID', style_specifications_yellow)
        sheet.write(header_row, header_col + 1, 'Employee Resident ID', style_specifications_yellow)
        sheet.write(header_row, header_col + 2, 'Employee Bank ID', style_specifications_yellow)
        sheet.write(header_row, header_col + 3, 'Employee Account Number', style_specifications_yellow)
        sheet.write(header_row, header_col + 4, 'Employee Name', style_specifications_yellow)
        sheet.write(header_row, header_col + 5, 'Payment Amount', style_specifications_yellow)
        sheet.write(header_row, header_col + 6, 'Employee Basic Salary', style_specifications_yellow)
        sheet.write(header_row, header_col + 7, 'Housing Allowance', style_specifications_yellow)
        sheet.write(header_row, header_col + 8, 'Other Earnings', style_specifications_yellow)
        sheet.write(header_row, header_col + 9, 'Deduction', style_specifications_yellow)
        sheet.write(header_row, header_col + 10, 'Regulatory Reporting', style_specifications_yellow)
        sheet.write(header_row, header_col + 11, 'Remarks', style_specifications_yellow)

        # n = header_col + 6
        # for i in list_rules:
        #     sheet.write(header_row, n, i, style_specifications_yellow)
        #     n += 1
        # sheet.write(header_row, n + 1, 'Regulatory Reporting', style_specifications_yellow)
        # sheet.write(header_row, n + 2, 'Remarks', style_specifications_yellow)

        if slips_ids:
            for slip in slips_ids:
                employee_id = slip.employee_id.id if slip.employee_id.id else ''
                employee_resident_id = slip.employee_id.labour_card_number if slip.employee_id.labour_card_number else ''
                employee_bank_id = slip.employee_id.bank_account_id.bank_id.display_name if slip.employee_id.bank_account_id.bank_id.display_name else ''
                employee_acc_number = slip.employee_id.bank_account_id.acc_number if slip.employee_id.bank_account_id.acc_number else ''
                employee_name = slip.employee_id.name if slip.employee_id.name else ''
                payment_amount = slip.net_wage if slip.net_wage else ''

                basic_salary = ''
                housing_allowance = ''
                total_deduction = ''
                other_earnings = ''
                allowance = 0
                deduction = 0
                other = 0
                for rule in slip.line_ids:
                    if rule.category_id.code == 'BASIC':
                        basic_salary = rule.amount
                    elif rule.category_id.code == 'ALW':
                        allowance += rule.amount
                        housing_allowance = allowance
                    elif rule.category_id.code == 'DED':
                        deduction += rule.amount
                        total_deduction = deduction
                    else:
                        other += rule.amount
                        other_earnings = other

                sheet.write(row + 1, col, count + 1, align)
                sheet.write(row + 1, col + 1, employee_resident_id, align)
                sheet.write(row + 1, col + 2, employee_bank_id, align)
                sheet.write(row + 1, col + 3, employee_acc_number, align)
                sheet.write(row + 1, col + 4, employee_name, align)
                sheet.write(row + 1, col + 5, f"{payment_amount:.2f}", align)
                sheet.write(row + 1, col + 6, f"{basic_salary:.2f}", align)
                sheet.write(row + 1, col + 7, f"{housing_allowance:.2f}", align)
                sheet.write(row + 1, col + 8, f"{other_earnings:.2f}", align)
                sheet.write(row + 1, col + 9, f"{total_deduction:.2f}", align)
                sheet.write(row + 1, col + 10, 'SAL', align)
                sheet.write(row + 1, col + 11, '', align)
                count += 1
                row += 1

        else:
            raise UserError(_('There is no payslips created for this month'))
