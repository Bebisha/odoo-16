import xlsxwriter
from datetime import datetime
from odoo import fields, models, api, _
from io import BytesIO
from odoo.tools import float_round

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class NetBalanceAgeingReport(models.TransientModel):
    _name = 'loan.summary.wizard'

    employee_id = fields.Many2one('hr.employee', string="Partner")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_emp_loan_summary(self):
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
        currency = self.company_id.currency_id
        decimal_places = currency.decimal_places
        domain = [('state', '=', 'approve')]
        if self.employee_id:
            domain.append(('employee_id', '=', self.employee_id.id))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        loan_summary = self.env['hr.loan'].search(domain)

        sheet = workbook.add_worksheet("Age wise Net Balance Xlsx Report")
        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 7)
        sheet.set_column(3, 4, 22)
        sheet.set_column(5, 9, 10)
        sheet.set_column(10, 10, 13)
        sheet.set_row(7, 35)
        date_style = workbook.add_format({'align': 'center', 'font_size': '10px', 'num_format': 'dd-mm-yyyy','border': 1})

        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'vcenter', 'align': 'center', 'border': 1, 'bold': True, 'text_wrap': True})
        head = workbook.add_format({'align': 'center','valign': 'vcenter', 'bold': True, 'font_size': '17px', 'font_color': 'black'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'border': 1, })
        sheet.merge_range('B4:K6', 'Summary of Employees Loan', head)
        sheet.write(7, 1, 'Sl.No', heading)
        sheet.write(7, 2, 'Emp. Code', heading)
        sheet.write(7, 3, 'Emp. Name', heading)
        sheet.write(7, 4, 'Position', heading)
        sheet.write(7, 5, 'Division', heading)
        sheet.write(7, 6, 'Loan Dt.', heading)
        sheet.write(7, 7, 'Loan Amt', heading)
        sheet.write(7, 8, 'Amount / Installment', heading)
        sheet.write(7, 9, 'Amount Recovered', heading)
        sheet.write(7, 10, 'Recoverable Balance', heading, )
        row = 8
        sl_no = 1
        total_loan_amount = 0
        total_amount_recovered = 0
        total_balance_to_recover = 0
        for loan in loan_summary:
            installment = loan.loan_amount / loan.duration
            rounded_installment = float_round(installment, precision_digits=decimal_places)
            sheet.write(row, 1, sl_no, txt)
            sheet.write(row, 2, loan.employee_id.trading_code or '', txt)
            sheet.write(row, 3, loan.employee_id.name or '', txt)
            sheet.write(row, 4, loan.employee_designation_id.name or '', txt)
            sheet.write(row, 5, loan.employee_id.company_id.name or '', txt)
            sheet.write(row, 6, loan.request_date or '', date_style)
            sheet.write(row, 7, loan.loan_amount or '', txt)
            total_loan_amount += loan.loan_amount
            sheet.write(row, 8, rounded_installment or '', txt)
            sheet.write(row, 9, loan.total_paid_amount, txt)
            total_amount_recovered += loan.total_paid_amount
            sheet.write(row, 10, loan.balance_amount or '', txt)
            total_balance_to_recover += loan.balance_amount
            row += 1
            sl_no += 1
        sheet.merge_range(row + 1, 1, row + 1, 6, 'Total', heading)
        sheet.write(row + 1, 7, total_loan_amount, heading)
        sheet.write(row + 1, 8, '', heading)
        sheet.write(row + 1, 9, total_amount_recovered, heading)
        sheet.write(row + 1, 10, total_balance_to_recover, heading)
        workbook.close()
