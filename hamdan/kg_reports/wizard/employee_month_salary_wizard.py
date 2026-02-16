import xlsxwriter
from datetime import datetime, date, timedelta
from odoo import fields, models, api, _
from io import BytesIO
from odoo.tools.float_utils import float_round

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class NetBalanceAgeingReport(models.TransientModel):
    _name = 'employee.month.salary.wizard'

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True, string="company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    month = fields.Selection([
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
        ('12', 'December'),
    ], string='Month', required=True)

    def years_selection(self):
        current_year = datetime.now().year
        years = []
        for year in range(current_year + 1, current_year - 10, -1):
            years.append((str(year), str(year)))
        return years

    year_field = fields.Selection(
        selection='years_selection',
        string="Year", required=True, default=str(datetime.now().year),
    )

    def print_monthly_salary_statement(self):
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
        report_name = 'Salary Monthly Report'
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
        month_value = dict(self._fields['month'].selection).get(self.month)
        sheet = workbook.add_worksheet("Salary Monthly Report")
        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 15)
        sheet.set_column(2, 2, 6)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 30)
        sheet.set_column(5, 5, 14)
        sheet.set_column(6, 6, 10)
        sheet.set_column(7, 7, 15)
        sheet.set_column(9, 10, 10)
        # sheet.set_column(11, 10, 15)
        sheet.set_row(8, 45)
        sheet.set_row(5, 30)
        sheet.set_row(4, 25)

        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#FFFFFF',
            'text_wrap': True,
        })
        date_format = workbook.add_format(
            {'font_size': 10, 'align': 'center', 'valign': 'vcenter', 'num_format': 'dd-mm-yyyy', 'border': 1,
             'bg_color': '#FFFFFF'})
        date_format_no_align = workbook.add_format(
            {'font_size': 10, 'align': 'center', 'valign': 'vcenter', 'num_format': 'dd-mm-yyyy',
             'bg_color': '#FFFFFF'})
        center_align = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#FFFFFF',
            'text_wrap': True,
        })
        right_align = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#FFFFFF',
            'num_format': '0.000'
        })
        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'text_wrap': True,
        })
        sub_heading = workbook.add_format({
            'font_size': 8,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'text_wrap': True,
        })
        heading_num = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'text_wrap': True,
            'num_format': '0.000'
        })
        heading_no_border = workbook.add_format({
            'font_size': 13,
            'align': 'center',
            'valign': 'top',
            'bold': True,
            'border': 0,
            'bg_color': '#FFFFFF',
            'text_wrap': True,
        })
        company_head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 15,
            'valign': 'vcenter',
            'font_color': '#000000',
            'bg_color': '#FFFFFF',
            'text_wrap': True,
        })
        sheet.merge_range(7, 1, 8, 1, 'Department', heading)
        sheet.merge_range(7, 2, 8, 2, 'Sl.No', heading)
        sheet.merge_range(7, 3, 8, 3, 'Emp Code', heading)
        sheet.merge_range(7, 4, 8, 4, 'Emp Name', heading)
        sheet.merge_range(7, 5, 8, 5, 'Trade', heading)
        sheet.merge_range(7, 6, 8, 6, 'Location', heading)
        sheet.merge_range(7, 7, 8, 7, 'Dt of Joining', heading)
        sheet.merge_range(7, 8, 8, 8, 'Payable Days', heading)
        sheet.merge_range(7, 9, 8, 9, 'OT Hours Leave Days', heading)
        sheet.merge_range(7, 10, 8, 10, 'OT Hours Week Days', heading)
        sheet.write(8, 11,  'BASIC', heading)

        employees = self.env['hr.employee'].search([('company_id', '=', self.company_id.id)])
        department_data = {}
        first_day_of_month = date(int(self.year_field), int(self.month), 1)
        if self.month == '12':
            last_day_of_month = date(int(self.year_field) + 1, 1, 1) - timedelta(days=1)
        else:
            last_day_of_month = date(int(self.year_field), int(self.month) + 1, 1) - timedelta(days=1)
        for employee in employees:
            department_id = employee.department_id.id
            if department_id not in department_data:
                department_data[department_id] = {
                    'department_name': employee.department_id.name,
                    'employee_ids': []}
            department_data[department_id]['employee_ids'].append(employee)
        row = 7
        sl_no = 1
        total_net_wage = 0
        last_col = 12
        end_allowance = 11
        pyslip = self.env['hr.payslip'].sudo().search(
            [('company_id', '=', self.company_id.id),
             ('state', 'in', ['done', 'paid']),
             ('date_to', '<=', last_day_of_month), ('date_to', '>=', first_day_of_month),
             ])
        alw_rules = pyslip.mapped('line_ids.salary_rule_id').filtered(lambda x: x.category_id.code == 'ALW')
        ded_rules = pyslip.mapped('line_ids.salary_rule_id').filtered(lambda x: x.category_id.code == 'DED')

        allowance_column_map = {}
        deduction_column_map = {}

        end_allowance = last_col
        for alw in alw_rules:
            sheet.write(row + 1, end_allowance, alw.name.upper(), sub_heading)
            allowance_column_map[alw.id] = end_allowance
            end_allowance += 1

        sheet.merge_range(row, last_col - 1, row, end_allowance, 'ALLOWANCE', heading)
        sheet.write(row + 1, end_allowance, "Total", heading)
        last_col = end_allowance + 1

        for ded in ded_rules:
            sheet.write(row + 1, last_col, ded.name.upper(), sub_heading)
            deduction_column_map[ded.id] = last_col
            last_col += 1

        sheet.merge_range(row, end_allowance + 1, row, last_col, 'DEDUCTION', heading)

        sheet.write(row + 1, last_col, "Total", heading)
        sheet.write(row + 1, last_col + 1, "NET SALARY", heading)
        sheet.write(row + 1, last_col + 2, "REMARKS", heading)
        sheet.merge_range(row, last_col + 1, row, last_col + 2, '', heading)

        row += 2
        total = {}
        for department_id, department_info in department_data.items():
            department_total = {}
            department_total_alw = 0
            department_total_ded = 0
            total_basic = 0
            dept_row = row
            department_have_emp = False
            department_total_net_wage = 0
            for employee in department_info['employee_ids']:
                payslips = pyslip.filtered(lambda x: x.employee_id == employee)
                if payslips:
                    department_have_emp = True
                for payslip in payslips:
                    extra_hours_objs = self.env['overtime.request'].sudo().search(
                        [('employee_id', '=', payslip.employee_id.id),
                         ('ot_batch_id.company_id', '=', self.company_id.id), ('state', '=', 'approve')]
                    ).filtered(
                        lambda x: x.effective_date.month == last_day_of_month.month and x.effective_date.year == int(
                            self.year_field))
                    ot_leave = extra_hours_objs.filtered(lambda l:l.type == 'leave_days')
                    ot_week = extra_hours_objs.filtered(lambda l:l.type == 'week_days')
                    leave_extra_hour = sum(ot_leave.mapped('hours_worked')) if ot_leave else 0
                    week_extra_hour = sum(ot_week.mapped('hours_worked')) if ot_leave else 0
                    basic = sum(payslip.line_ids.filtered(lambda b: b.category_id.code == 'BASIC').mapped(
                        'amount'))

                    trade = payslip.employee_id.job_id.name if payslip.employee_id.job_id else ''
                    location = payslip.employee_id.work_location_id.name if payslip.employee_id.work_location_id else ''
                    sheet.set_row(row, 27)
                    sheet.write(row, 2, sl_no, center_align)
                    sheet.write(row, 3, payslip.employee_id.employee_code, center_align)
                    sheet.write(row, 4, str(payslip.employee_id.name).upper(), left_align)
                    sheet.write(row, 5, trade, center_align)
                    sheet.write(row, 6, location, center_align)
                    sheet.write(row, 7, payslip.employee_id.joining_date, date_format)
                    sheet.write(row, 8, sum(payslip.worked_days_line_ids.mapped('number_of_days')), center_align)
                    sheet.write(row, 9, leave_extra_hour, center_align)
                    sheet.write(row, 10, week_extra_hour, center_align)
                    sheet.write(row, 11, basic, right_align)
                    sl_no += 1
                    total_basic += basic
                    all_col = 12
                    for alw in alw_rules:
                        alw_rule = payslip.line_ids.filtered(lambda l: l.salary_rule_id.id == alw.id)
                        if alw_rule:
                            sheet.write(row, all_col, alw_rule.total if alw_rule.total else 0,
                                        right_align)
                            if department_total.get(alw.id):
                                department_total[alw.id] += alw_rule.total
                            else:
                                department_total[alw.id] = alw_rule.total
                        else:
                            sheet.write(row, all_col, '',
                                        right_align)
                        all_col += 1

                    total_alw = sum(
                        rec.total for rec in payslip.line_ids if rec.category_id.code == 'ALW'
                    ) + basic
                    department_total_alw += total_alw
                    department_total['alw_total'] = department_total_alw

                    sheet.write(row, all_col, total_alw, right_align)
                    all_col += 1
                    for ded in ded_rules:
                        ded_rule = payslip.line_ids.filtered(lambda l: l.salary_rule_id.id == ded.id)
                        if ded_rule:
                            sheet.write(row, all_col, ded_rule.total if ded_rule.total else 0,
                                        right_align)
                            if department_total.get(ded.id):
                                department_total[ded.id] += ded_rule.total
                            else:
                                department_total[ded.id] = ded_rule.total
                        else:
                            sheet.write(row, all_col, '', right_align)
                        all_col += 1

                    total_deduction = sum(
                        rec.total for rec in payslip.line_ids if rec.category_id.code == 'DED'
                    )
                    department_total_ded += total_deduction
                    department_total['ded_total'] = department_total_ded

                    sheet.write(row, all_col, total_deduction, right_align)
                    sheet.write(row, all_col + 1, payslip.net_wage, right_align)
                    department_total_net_wage += payslip.net_wage
                    sheet.write(row, all_col + 2, '', right_align)

                    row += 1

            if department_have_emp:

                sheet.merge_range(dept_row, 1, row, 1, str(department_info['department_name']).upper(), sub_heading)

                sheet.merge_range(row, 2, row, 10, f"Department wise Total ",
                                  heading)
                sheet.write(row, 11, total_basic, heading_num)
                if total.get('basic'):
                    total['basic'] += total_basic
                else:
                    total['basic'] = total_basic

                alw_total_col = 12
                for alw in alw_rules:
                    if department_total.get(alw.id):
                        sheet.write(row, alw_total_col, department_total[alw.id], heading_num)
                        if total.get(alw.id):
                            total[alw.id] += department_total[alw.id]
                        else:
                            total[alw.id] = department_total[alw.id]
                    else:
                        sheet.write(row, alw_total_col, "", heading_num)
                    alw_total_col += 1
                sheet.write(row, alw_total_col, department_total['alw_total'], heading_num)
                if total.get('alw_total'):
                    total['alw_total'] += department_total['alw_total']
                else:
                    total['alw_total'] = department_total['alw_total']
                alw_total_col += 1
                for ded in ded_rules:
                    if department_total.get(ded.id):
                        sheet.write(row, alw_total_col, department_total[ded.id], heading_num)
                        if total.get(ded.id):
                            total[ded.id] += department_total[ded.id]
                        else:
                            total[ded.id] = department_total[ded.id]
                    else:
                        sheet.write(row, alw_total_col, "", heading_num)
                    alw_total_col += 1

                sheet.write(row, alw_total_col, department_total['ded_total'], heading_num)
                if total.get('ded_total'):
                    total['ded_total'] += department_total['ded_total']
                else:
                    total['ded_total'] = department_total['ded_total']
                total_net_wage += department_total_net_wage
                sheet.write(row, alw_total_col + 1, department_total_net_wage, heading_num)
                sheet.write(row, alw_total_col + 2, "", heading_num)
                sheet.merge_range(row + 1, 1, row + 1, last_col + 2, "", heading_num)
                sheet.set_row(row, 25)

                row += 2
        today_date = datetime.today().strftime("%d-%m-%Y")
        sheet.merge_range(4, 1, 4, last_col, self.company_id.name, company_head)
        sheet.merge_range(4, last_col+1, 4, last_col+2, today_date, date_format_no_align)
        sheet.merge_range(5, 1, 5, last_col + 1, f'Salary Statement of the Month of {month_value} {self.year_field}',
                          heading_no_border)
        # sheet.merge_range(row, 1, row, last_col + 2, f"Total : {total_net_wage}", heading)
        sheet.merge_range(row, 1, row, 10, f"Total ",
                          heading)
        if total:
            sheet.write(row, 11, total['basic'], heading_num)
            net_total_col = 12
            for alw in alw_rules:
                if total.get(alw.id):
                    sheet.write(row, net_total_col, total[alw.id], heading_num)
                else:
                    sheet.write(row, net_total_col, '', heading_num)
                net_total_col += 1
            sheet.write(row, net_total_col, total['alw_total'], heading_num)
            net_total_col += 1
            for ded in ded_rules:
                sheet.write(row, net_total_col, total[ded.id], heading_num)
                net_total_col += 1
            sheet.write(row, net_total_col, total['ded_total'], heading_num)
            sheet.write(row, net_total_col + 1, total_net_wage, heading_num)
            sheet.write(row, net_total_col + 2, "", heading_num)

        workbook.close()
