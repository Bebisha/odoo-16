import xlsxwriter
from datetime import datetime
from odoo import fields, models
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class NetBalanceAgeingReport(models.TransientModel):
    _name = 'salary.yearly.wise.wizard'

    company_ids = fields.Many2many('res.company', default=lambda self: self.env.company, string="company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def years_selection(self):
        current_year = datetime.now().year
        years = []
        for year in range(current_year + 1, current_year - 10, -1):
            years.append((str(year), str(year)))
        return years

    year_field = fields.Selection(
        selection='years_selection',
        string="Year", default=str(datetime.now().year),
    )

    def print_division_wise_yearly_salary_report(self):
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
        report_name = 'Division Wise Yearly Salary'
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
        sheet = workbook.add_worksheet("Division Wise Yearly Salary")
        sheet.set_column(1, 1, 5)
        sheet.set_column(3, 3, 15)
        sheet.set_row(7, 30)
        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'vcenter', 'align': 'center', 'border': 2, 'bold': True, 'text_wrap': True})
        head = workbook.add_format({'align': 'center', 'bold': True, 'font_size': '15px', 'font_color': 'black'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'border': 2, })
        txt_brdrlss = workbook.add_format({'align': 'center', 'font_size': '10px', 'bold': True})

        sheet.write(7, 1, 'Sl.No', heading)
        sheet.write(7, 2, 'Month', heading)
        sheet.write(7, 3, 'Employee type', heading)
        sheet.merge_range(8, 2, 9, 2, 'Jan', txt)
        sheet.merge_range(10, 2, 11, 2, 'Feb', txt)
        sheet.merge_range(12, 2, 13, 2, 'Mar', txt)
        sheet.merge_range(14, 2, 15, 2, 'Apr', txt)
        sheet.merge_range(16, 2, 17, 2, 'May', txt)
        sheet.merge_range(18, 2, 19, 2, 'Jun', txt)
        sheet.merge_range(20, 2, 21, 2, 'Jul', txt)
        sheet.merge_range(22, 2, 23, 2, 'Aug', txt)
        sheet.merge_range(24, 2, 25, 2, 'Sep', txt)
        sheet.merge_range(26, 2, 27, 2, 'Oct', txt)
        sheet.merge_range(28, 2, 29, 2, 'nov', txt)
        sheet.merge_range(30, 2, 31, 2, 'Dec', txt)

        sheet.merge_range(8, 1, 9, 1, 'Jan', txt)
        sheet.merge_range(10, 1, 11, 1, 'Feb', txt)
        sheet.merge_range(12, 1, 13, 1, 'Mar', txt)
        sheet.merge_range(14, 1, 15, 1, 'Apr', txt)
        sheet.merge_range(16, 1, 17, 1, 'May', txt)
        sheet.merge_range(18, 1, 19, 1, 'Jun', txt)
        sheet.merge_range(20, 1, 21, 1, 'Jul', txt)
        sheet.merge_range(22, 1, 23, 1, 'Aug', txt)
        sheet.merge_range(24, 1, 25, 1, 'Sep', txt)
        sheet.merge_range(26, 1, 27, 1, 'Oct', txt)
        sheet.merge_range(28, 1, 29, 1, 'nov', txt)
        sheet.merge_range(30, 1, 31, 1, 'Dec', txt)
        row = 6
        sl_no = 1
        col = 4
        for no in range(8, 32, 2):
            sheet.write(no, 1, sl_no, txt)
            sheet.write(no, 3, "Omani", txt)
            sheet.write(no + 1, 3, "Expats", txt)
            sl_no += 1
        for company in self.company_ids:
            sheet.merge_range(7, col, 7, col + 1, company.name, heading)
            salary_of_omani_jan = 0
            salary_of_omani_feb = 0
            salary_of_omani_mar = 0
            salary_of_omani_apr = 0
            salary_of_omani_may = 0
            salary_of_omani_jun = 0
            salary_of_omani_july = 0
            salary_of_omani_aug = 0
            salary_of_omani_sep = 0
            salary_of_omani_oct = 0
            salary_of_omani_nov = 0
            salary_of_omani_dec = 0
            nmbr_of_omani_jan = 0
            nmbr_of_omani_feb = 0
            nmbr_of_omani_mar = 0
            nmbr_of_omani_apr = 0
            nmbr_of_omani_may = 0
            nmbr_of_omani_jun = 0
            nmbr_of_omani_jul = 0
            nmbr_of_omani_aug = 0
            nmbr_of_omani_sep = 0
            nmbr_of_omani_oct = 0
            nmbr_of_omani_nov = 0
            nmbr_of_omani_dec = 0

            salary_of_expats_jan = 0
            salary_of_expats_feb = 0
            salary_of_expats_mar = 0
            salary_of_expats_apr = 0
            salary_of_expats_may = 0
            salary_of_expats_jun = 0
            salary_of_expats_july = 0
            salary_of_expats_aug = 0
            salary_of_expats_sep = 0
            salary_of_expats_oct = 0
            salary_of_expats_nov = 0
            salary_of_expats_dec = 0
            nmbr_of_expats_jan = 0
            nmbr_of_expats_feb = 0
            nmbr_of_expats_mar = 0
            nmbr_of_expats_apr = 0
            nmbr_of_expats_may = 0
            nmbr_of_expats_jun = 0
            nmbr_of_expats_jul = 0
            nmbr_of_expats_aug = 0
            nmbr_of_expats_sep = 0
            nmbr_of_expats_oct = 0
            nmbr_of_expats_nov = 0
            nmbr_of_expats_dec = 0

            total_employee = 0
            total_salary = 0

            payslips = self.env['hr.payslip'].search([('company_id', '=', company.id), ('state', '=', "paid")])
            for payslip in payslips:
                if payslip.employee_id.country_id.name == "Oman":
                    if self.year_field == str(payslip.date_from.year):
                        total_salary += payslip.net_wage
                        total_employee += 1
                        if payslip.date_from.month == 1:
                            salary_of_omani_jan += payslip.net_wage
                            nmbr_of_omani_jan += 1
                        elif payslip.date_from.month == 2:
                            salary_of_omani_feb += payslip.net_wage
                            nmbr_of_omani_feb += 1
                        elif payslip.date_from.month == 3:
                            salary_of_omani_mar += payslip.net_wage
                            nmbr_of_omani_mar += 1
                        elif payslip.date_from.month == 4:
                            salary_of_omani_apr += payslip.net_wage
                            nmbr_of_omani_apr += 1
                        elif payslip.date_from.month == 5:
                            salary_of_omani_may += payslip.net_wage
                            nmbr_of_omani_may += 1
                        elif payslip.date_from.month == 6:
                            salary_of_omani_jun += payslip.net_wage
                            nmbr_of_omani_jun += 1
                        elif payslip.date_from.month == 7:
                            salary_of_omani_july += payslip.net_wage
                            nmbr_of_omani_jul += 1
                        elif payslip.date_from.month == 8:
                            salary_of_omani_aug += payslip.net_wage
                            nmbr_of_omani_aug += 1
                        elif payslip.date_from.month == 9:
                            salary_of_omani_sep += payslip.net_wage
                            nmbr_of_omani_sep += 1
                        elif payslip.date_from.month == 10:
                            salary_of_omani_oct += payslip.net_wage
                            nmbr_of_omani_oct += 1
                        elif payslip.date_from.month == 11:
                            salary_of_omani_nov += payslip.net_wage
                            nmbr_of_omani_nov += 1
                        elif payslip.date_from.month == 12:
                            salary_of_omani_dec += payslip.net_wage
                            nmbr_of_omani_dec += 1

                else:
                    if self.year_field == str(payslip.date_from.year):
                        total_salary += payslip.net_wage
                        total_employee += 1
                        if payslip.date_from.month == 1:
                            salary_of_expats_jan += payslip.net_wage
                            nmbr_of_expats_jan += 1
                        elif payslip.date_from.month == 2:
                            salary_of_expats_feb += payslip.net_wage
                            nmbr_of_expats_feb += 1
                        elif payslip.date_from.month == 3:
                            salary_of_expats_mar += payslip.net_wage
                            nmbr_of_expats_mar += 1
                        elif payslip.date_from.month == 4:
                            salary_of_expats_apr += payslip.net_wage
                            nmbr_of_expats_apr += 1
                        elif payslip.date_from.month == 5:
                            salary_of_expats_may += payslip.net_wage
                            nmbr_of_expats_may += 1
                        elif payslip.date_from.month == 6:
                            salary_of_expats_jun += payslip.net_wage
                            nmbr_of_expats_jun += 1
                        elif payslip.date_from.month == 7:
                            salary_of_expats_july += payslip.net_wage
                            nmbr_of_expats_jul += 1
                        elif payslip.date_from.month == 8:
                            salary_of_expats_aug += payslip.net_wage
                            nmbr_of_expats_aug += 1
                        elif payslip.date_from.month == 9:
                            salary_of_expats_sep += payslip.net_wage
                            nmbr_of_expats_sep += 1
                        elif payslip.date_from.month == 10:
                            salary_of_expats_oct += payslip.net_wage
                            nmbr_of_expats_oct += 1
                        elif payslip.date_from.month == 11:
                            salary_of_expats_nov += payslip.net_wage
                            nmbr_of_expats_nov += 1
                        elif payslip.date_from.month == 12:
                            salary_of_expats_dec += payslip.net_wage
                            nmbr_of_expats_dec += 1
            sheet.write(8, col, nmbr_of_omani_jan, txt)
            sheet.write(8, col + 1, salary_of_omani_jan, txt)
            sheet.write(9, col, nmbr_of_expats_jan, txt)
            sheet.write(9, col + 1, salary_of_expats_jan, txt)

            sheet.write(10, col, nmbr_of_omani_feb, txt)
            sheet.write(10, col + 1, salary_of_omani_feb, txt)
            sheet.write(11, col, nmbr_of_expats_feb, txt)
            sheet.write(11, col + 1, salary_of_expats_feb, txt)

            sheet.write(12, col, nmbr_of_omani_mar, txt)
            sheet.write(12, col + 1, salary_of_omani_mar, txt)
            sheet.write(13, col, nmbr_of_expats_mar, txt)
            sheet.write(13, col + 1, salary_of_expats_mar, txt)

            sheet.write(14, col, nmbr_of_omani_apr, txt)
            sheet.write(14, col + 1, salary_of_omani_apr, txt)
            sheet.write(15, col, nmbr_of_expats_apr, txt)
            sheet.write(15, col + 1, salary_of_expats_apr, txt)

            sheet.write(16, col, nmbr_of_omani_may, txt)
            sheet.write(16, col + 1, salary_of_omani_may, txt)
            sheet.write(17, col, nmbr_of_expats_may, txt)
            sheet.write(17, col + 1, salary_of_expats_may, txt)

            sheet.write(18, col, nmbr_of_omani_jun, txt)
            sheet.write(18, col + 1, salary_of_omani_jun, txt)
            sheet.write(19, col, nmbr_of_expats_jun, txt)
            sheet.write(19, col + 1, salary_of_expats_jun, txt)

            sheet.write(20, col, nmbr_of_omani_jul, txt)
            sheet.write(20, col + 1, salary_of_omani_july, txt)
            sheet.write(21, col, nmbr_of_expats_jul, txt)
            sheet.write(21, col + 1, salary_of_expats_july, txt)

            sheet.write(22, col, nmbr_of_omani_aug, txt)
            sheet.write(22, col + 1, salary_of_omani_aug, txt)
            sheet.write(23, col, nmbr_of_expats_aug, txt)
            sheet.write(23, col + 1, salary_of_expats_aug, txt)

            sheet.write(24, col, nmbr_of_omani_sep, txt)
            sheet.write(24, col + 1, salary_of_omani_sep, txt)
            sheet.write(25, col, nmbr_of_expats_sep, txt)
            sheet.write(25, col + 1, salary_of_expats_sep, txt)

            sheet.write(26, col, nmbr_of_omani_oct, txt)
            sheet.write(26, col + 1, salary_of_omani_oct, txt)
            sheet.write(27, col, nmbr_of_expats_oct, txt)
            sheet.write(27, col + 1, salary_of_expats_oct, txt)

            sheet.write(28, col, nmbr_of_omani_nov, txt)
            sheet.write(28, col + 1, salary_of_omani_nov, txt)
            sheet.write(29, col, nmbr_of_expats_nov, txt)
            sheet.write(29, col + 1, salary_of_expats_nov, txt)

            sheet.write(30, col, nmbr_of_omani_dec, txt)
            sheet.write(30, col + 1, salary_of_omani_dec, txt)
            sheet.write(31, col, nmbr_of_expats_dec, txt)
            sheet.write(31, col + 1, salary_of_expats_dec, txt)
            sheet.write(32, col, total_employee, txt)
            sheet.write(32, col + 1, total_salary, txt)
            col += 2

        sheet.merge_range(3, 1, 4, col - 1, 'DIVISION WISE YEARLY REPORT', head)
        sheet.merge_range(5, 1, 5, 2, 'salary year : ', txt_brdrlss)
        sheet.write(5, 3, self.year_field, txt_brdrlss)
        sheet.merge_range(32, 1, 32, 3, 'Total : ', txt)

        workbook.close()
