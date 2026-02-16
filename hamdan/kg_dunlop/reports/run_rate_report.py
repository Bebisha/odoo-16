import calendar
from odoo import fields, models, api
import xlsxwriter
import datetime

from datetime import timedelta
from io import BytesIO
from datetime import datetime, date

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class RunRateReport(models.TransientModel):
    _name = 'run.rate.report'

    date = fields.Date(string='Date')
    type = fields.Selection(selection=[('branch', 'Branch'), ('sales person', 'Sales Person')], string="Type",
                            required=True)
    gp_percentage = fields.Float(string='GP Percentage', default=0.27)
    is_collection = fields.Boolean(string='Is Collection')
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.model
    def get_lines(self, form):
        res = []
        if self.type == 'branch':
            res_branch = self.env['res.branch'].search([])
            for branch in res_branch:
                name = branch.name
                res_branch_line = branch.branch_ids
                if res_branch_line:
                    monthly_branch_target = sum(res_branch_line.mapped('target'))
                    year = res_branch_line[0].year
                    month = res_branch_line[0].month
                    sales_dict = {
                        'user_name': name,
                        'year': year,
                        'month': month,
                        'week_number': [],
                    }
                    monthly_branch_achieved = 0
                    total_branch_achieved_sale = 0
                    total_monthly_branch_target = 0
                    total_monthly_branch_achieved = 0
                    total_monthly_branch_percentage_achieved = 0
                    total_sale_target = 0
                    total_work_days = 0
                    for index, sale_date in enumerate(form['week_date']):
                        start_date = sale_date[-1]
                        end_date = sale_date[0]
                        date_start = datetime.strptime(start_date, '%d.%m.%Y').date()
                        date_end = datetime.strptime(end_date, '%d.%m.%Y').date()
                        total_working_list = []

                        for s_date in sale_date:
                            d_object = datetime.strptime(s_date, '%d.%m.%Y').date()
                            if d_object.weekday() >= 0 and (d_object.weekday() <= 3 or d_object.weekday() == 6):
                                total_working_list.append(d_object)
                        total_work_days += len(total_working_list)
                    for index, sale_date in enumerate(form['week_date']):
                        sales = self.env['sale.order'].search(
                            [('state', '=', 'sale'), ('branch_id', '=', branch.id)])
                        start_date = sale_date[-1]
                        end_date = sale_date[0]
                        date_start = datetime.strptime(start_date, '%d.%m.%Y').date()
                        date_end = datetime.strptime(end_date, '%d.%m.%Y').date()
                        filtered_sale = sales.filtered(
                            lambda line: date_end <= line.date_order.date() <= date_start)

                        working_dates = []
                        for s_date in sale_date:
                            d_object = datetime.strptime(s_date, '%d.%m.%Y').date()
                            if d_object.weekday() >= 0 and (d_object.weekday() <= 3 or d_object.weekday() == 6):
                                working_dates.append(d_object)
                        working_dates_len = len(working_dates)
                        if working_dates_len >= 0:

                            target = (monthly_branch_target / total_work_days) * working_dates_len
                            achieved_sale = sum(filtered_sale.mapped('amount_total'))
                            monthly_branch_achieved += achieved_sale
                            week_day = sale_date[-1]
                            datetime_object = datetime.strptime(week_day, '%d.%m.%Y').date()
                            week_number = datetime_object.isocalendar()[1]
                            percentage_achieved = 0
                            if target:
                                percentage_achieved = (achieved_sale / target) * 100
                            monthly_percentage_achieved = (monthly_branch_achieved / monthly_branch_target) * 100
                            total_branch_achieved_sale += achieved_sale
                            total_monthly_branch_target += monthly_branch_target
                            total_monthly_branch_achieved += monthly_branch_achieved
                            total_monthly_branch_percentage_achieved += monthly_percentage_achieved
                            total_sale_target += target
                            wk_number = {week_number: {
                                'weekly_target': target,
                                'weekly_achieved': achieved_sale,
                                'percentage_achieved': percentage_achieved
                            }}
                            monthly = {'monthly_target': {
                                'monthly_target': monthly_branch_target,
                                'monthly_achieved': monthly_branch_achieved,
                                'monthly_percentage_achieved': monthly_percentage_achieved
                            }}
                            sales_dict['week_number'].append(wk_number)
                            sales_dict.update(monthly)

                    sales_total = {
                        'total_sale_target': total_sale_target,
                        'total_achieved_sale': total_branch_achieved_sale,
                        'monthly_target': {
                            'total_monthly_target': total_monthly_branch_target,
                            'total_monthly_achieved': total_monthly_branch_achieved,

                        }
                    }

                    result = {
                        'sales_dict': sales_dict,
                        'sales_total': sales_total,
                    }
                    res.append(result)
            return res

        else:
            gp_percentage = self.gp_percentage
            sales_person = self.env['crm.team.member'].search([])
            sale_collection = []
            for team_member in sales_person:
                user_id = team_member.user_id
                user_name = user_id.name
                amount = 0
                sales_person_line = team_member.sales_person_ids
                for team_member_line in sales_person_line:
                    monthly_target = team_member_line.monthly_target
                    year = team_member_line.year
                    month = team_member_line.month
                    monthly_collection_target = team_member_line.monthly_collection_target
                    if self.is_collection:
                        account_payment = self.env['account.payment'].search(
                            [('state', '=', 'posted'), ('payment_type', '=', 'inbound'),
                             ('sales_person', '=', user_id.id)])
                        for account in account_payment:
                            if account:
                                amount += account.amount
                        sales_collection = {
                            'user_name': user_name,
                            'monthly_collection_target': monthly_collection_target,
                            'year': year,
                            'month': month,
                            'amount': amount,
                        }
                        sale_collection.append(sales_collection)
                    # else:
                    week_date = form['week_date']
                    chosen_date = self.date
                    first_day_of_month = date(chosen_date.year, chosen_date.month, 1)

                    monthly_target = team_member_line.monthly_target

                    monthly_achieved = 0
                    total_sale_target = 0
                    total_achieved_sale = 0
                    total_monthly_target = 0
                    total_monthly_achieved = 0
                    total_monthly_percentage_achieved = 0.00

                    sales_dict = {
                        'user_name': user_name,
                        'year': year,
                        'month': month,
                        'week_number': [],

                    }
                    margin = 0
                    total_work_days = 0
                    for index, sale_date in enumerate(form['week_date']):
                        start_date = sale_date[-1]
                        end_date = sale_date[0]
                        date_start = datetime.strptime(start_date, '%d.%m.%Y').date()
                        date_end = datetime.strptime(end_date, '%d.%m.%Y').date()
                        total_working_list = []

                        for s_date in sale_date:
                            d_object = datetime.strptime(s_date, '%d.%m.%Y').date()
                            if d_object.weekday() >= 0 and (d_object.weekday() <= 3 or d_object.weekday() == 6):
                                total_working_list.append(d_object)
                        total_work_days += len(total_working_list)
                    for index, sale_date in enumerate(form['week_date']):
                        weekly_sale = self.env['sale.order'].search(
                            [('state', '=', 'sale'),
                             ('user_id', '=', user_id.id)])
                        start_date = sale_date[-1]
                        end_date = sale_date[0]
                        date_start = datetime.strptime(start_date, '%d.%m.%Y').date()
                        date_end = datetime.strptime(end_date, '%d.%m.%Y').date()
                        filtered_sale = weekly_sale.filtered(
                            lambda line: date_end <= line.date_order.date() <= date_start)
                        working_dates = []
                        for s_date in sale_date:
                            d_object = datetime.strptime(s_date, '%d.%m.%Y').date()
                            if d_object.weekday() >= 0 and (d_object.weekday() <= 3 or d_object.weekday() == 6):
                                working_dates.append(d_object)
                        working_dates_len = len(working_dates)
                        if working_dates_len >= 0:
                            target = (monthly_target / total_work_days) * working_dates_len
                            for m in filtered_sale:
                                margin += m.margin

                            achieved_sale = sum(filtered_sale.mapped('amount_total'))
                            monthly_achieved += achieved_sale
                            week_day = sale_date[-1]
                            datetime_object = datetime.strptime(week_day, '%d.%m.%Y').date()
                            week_number = datetime_object.isocalendar()[1]
                            percentage_achieved = 0
                            if target:
                                percentage_achieved = (achieved_sale / target) * 100
                            monthly_percentage_achieved = (monthly_achieved / monthly_target) * 100
                            gp_target = monthly_target * gp_percentage
                            gp_percentage_achieved = margin / gp_target
                            total_sale_target += target
                            total_achieved_sale += achieved_sale
                            total_monthly_target += monthly_target
                            total_monthly_achieved += monthly_achieved
                            total_monthly_percentage_achieved += monthly_percentage_achieved
                            week_number = {week_number: {
                                'weekly_target': target,
                                'weekly_achieved': achieved_sale,
                                'percentage_achieved': percentage_achieved,
                                'week_number': week_number
                            }}
                            monthly = {'monthly_target': {
                                'monthly_target': monthly_target,
                                'monthly_achieved': monthly_achieved,
                                'monthly_percentage_achieved': monthly_percentage_achieved
                            }}
                            gp = {'gp_target': {
                                'gp_target': gp_target,
                                'gp_achieved': margin,
                                'gp_percentage_achieved': abs(gp_percentage_achieved)
                            }}

                            sales_dict['week_number'].append(week_number)

                    sales_total = {
                        'total_sale_target': total_sale_target,
                        'total_achieved_sale': total_achieved_sale,
                        'monthly_target': {
                            'total_monthly_target': total_monthly_target,
                            'total_monthly_achieved': total_monthly_achieved,

                        }
                    }
                    sales_dict.update(monthly)
                    sales_dict.update(gp)

                    result = {
                        'sales_dict': sales_dict,
                        'sales_total': sales_total,
                        'sale_collection': sale_collection}
                    res.append(result)
            return res

    def xlsx_report(self):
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
        report_name = 'Run Rate Report'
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
        date_style = workbook.add_format({'align': 'center', 'font_size': '10px', 'num_format': 'dd-mm-yyyy'})
        sheet = workbook.add_worksheet("Run Rate Report")
        sheet.set_column(0, 1, 18)
        target_row = 1
        row_height = 40
        sheet.set_row(target_row, row_height)

        align = workbook.add_format({'font_size': '10px', 'valign': 'vcenter', 'border': 1, "num_format": "0.00",'align': 'center'})
        user_align = workbook.add_format({'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'left'})
        achieve_align = workbook.add_format(
            {"num_format": "0.00", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'right'})
        total_align = workbook.add_format(
            {"num_format": "0.00", 'bold': 1, 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'right'})
        gp_align = workbook.add_format({'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
                                        'bg_color': '#ed7d31', 'font_color': 'white'})
        monthly_txt_align = workbook.add_format(
            {'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
             'bg_color': '#70ad47', 'font_color': 'white'})
        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'valign': 'vcenter',
             'bg_color': '#4472c4', 'font_color': 'white'})
        gp_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'valign': 'vcenter',
             'bg_color': '#ed7d31', 'font_color': 'white'})
        monthly_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'valign': 'vcenter',
             'bg_color': '#70ad47', 'font_color': 'white'})
        total_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'left', 'border': 1, 'valign': 'vcenter'})
        total_bold_heading = workbook.add_format(
            {'font_size': '10px', 'bold': 1, 'align': 'left', 'border': 1, 'valign': 'vcenter'})
        collection_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'bold': True, 'valign': 'vcenter',
             'bg_color': '#bfbfbf', 'font_color': 'black'})
        collection_sub_heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'valign': 'vcenter',
             'bg_color': '#92d050', 'font_color': 'black'})
        total_txt = workbook.add_format(
            {"num_format": "0.00", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
             'bg_color': '#ed7d31',
             'font_color': 'white'})
        gp_total_txt = workbook.add_format(
            {'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center', 'bg_color': '#ed7d31',
             'font_color': 'white'})
        total_txt_monthly = workbook.add_format(
            {'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center', 'bg_color': '#70ad47',
             'font_color': 'white'})
        percent_monthly_format = workbook.add_format(
            {"num_format": "0.00%", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
             'bg_color': '#70ad47', 'font_color': 'white'})
        percent_format = workbook.add_format(
            {"num_format": "0.00%", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center'})
        sale_person_percent_format = workbook.add_format(
            {"num_format": "0.00%", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'right'})
        total_sale_person_percent_format = workbook.add_format(
            {"num_format": "0.00%", 'bold': 1, 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'right'})
        percent_format_total = workbook.add_format(
            {"num_format": "0.00%", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
             'bg_color': '#ed7d31', 'font_color': 'white'})
        monthly_percent_format_total = workbook.add_format(
            {"num_format": "0.00%", 'font_size': '10px', 'valign': 'vcenter', 'border': 1, 'align': 'center',
             'bg_color': '#70ad47', 'font_color': 'white'})
        week_list = []
        date_list = []
        date_day_list = []
        week_date = []

        # for rec in self:
        chosen_date = self.date
        month = datetime.strftime(chosen_date, '%-m')
        year = datetime.strftime(chosen_date, '%Y')
        month_name = calendar.month_name[chosen_date.month].upper()
        first_day_of_month = date(chosen_date.year, chosen_date.month, 1)

        last_day = calendar.monthrange(chosen_date.year, chosen_date.month)[1]
        last_day_date = date(chosen_date.year, chosen_date.month, last_day)
        days_in_first_week = (6 - first_day_of_month.weekday()) % 7
        if days_in_first_week == 0:
            days_in_first_week = 7
        days_in_first_week = min(days_in_first_week, (last_day_date - first_day_of_month).days + 1)
        range1 = (first_day_of_month, first_day_of_month + timedelta(days=days_in_first_week - 1))
        date_list.append(range1)
        current_date = first_day_of_month + timedelta(days=days_in_first_week)
        range_num = 2
        while current_date <= last_day_date:
            range_end_date = current_date + timedelta(days=6)
            range_end_date = min(range_end_date, last_day_date)
            date_range = (current_date, range_end_date)
            date_list.append(date_range)
            current_date += timedelta(days=7)
            range_num += 1
        week_days_list = []
        for date_range in date_list:
            start_date, end_date = date_range
            current_date = start_date
            week_dates = []
            list = []

            while current_date <= end_date:
                date_day_list.append(current_date.strftime("%d.%m.%Y"))
                if current_date.weekday() >= 0 and (current_date.weekday() <= 3 or current_date.weekday() == 6):
                    list.append(current_date.strftime('%d.%m.%Y'))

                if current_date.weekday() <= 7:
                    week_dates.append(current_date.strftime('%d.%m.%Y'))
                current_date += timedelta(days=1)
            week_date.append(week_dates)
            working_days = len(list)
            week_list.append(working_days)

            if len(week_dates) > 0:
                week_days_list.append(week_dates[0] + ' to ' + week_dates[-1])
        week = {
            'week_days': week_days_list,
            'week_count': week_list,
            'week_dates': week_dates,
            'date_day_list': date_day_list,
            'week_date': week_date,
        }
        data['form'].update(week)
        line = self.get_lines(data['form'])
        row = 0
        col = 0

        if self.type == 'branch':
            sheet.merge_range('A1:A2', 'BRANCHES', heading)
            for i in data['form']['week_days']:
                sheet.merge_range(row, col + 1, row, col + 3, i, heading)
                sheet.write(row + 1, col + 1, 'TARGET', heading)
                sheet.write(row + 1, col + 2, 'ACHIEVED', heading)
                sheet.write(row + 1, col + 3, '% ACHIEVED', heading)
                col = col + 3
                sheet.set_column(col + 1, col + 3, 18)
                sheet.merge_range(row, col + 1, row, col + 3, 'MONTHLY TOTAL', monthly_heading)
                sheet.write(row + 1, col + 1, 'TARGET', monthly_heading)
                sheet.write(row + 1, col + 2, 'ACHIEVED', monthly_heading)
                sheet.write(row + 1, col + 3, 'ACHIEVED', monthly_heading)
                sheet.set_column(0, col, 18)
            week_1 = 0
            week_2 = 0
            week_3 = 0
            week_4 = 0
            week_5 = 0
            week_6 = 0
            week_achieved_1 = 0
            week_achieved_2 = 0
            week_achieved_3 = 0
            week_achieved_4 = 0
            week_achieved_5 = 0
            week_achieved_6 = 0
            week_per_achieved_1 = 0
            week_per_achieved_2 = 0
            week_per_achieved_3 = 0
            week_per_achieved_4 = 0
            week_per_achieved_5 = 0
            week_per_achieved_6 = 0

            monthly_total = 0
            monthly_achieved_total = 0
            monthly_per_achieved_total = 0
            weekly_achieved_total = 0
            for person in line:
                col = 0
                if person['sales_dict']['year'] == year and person['sales_dict']['month'] == month:
                    sheet.write(row + 2, col, person['sales_dict']['user_name'], user_align)

                    col = 0
                    total = 0
                    count = 0

                    for i in person['sales_dict']['week_number']:
                        key_value = [key for key in i]
                        val = i.get(key_value[0])
                        if count == 0:
                            week_1 += val['weekly_target']
                            week_achieved_1 += val['weekly_achieved']
                            week_per_achieved_1 += val['percentage_achieved']
                        elif count == 1:
                            week_2 += val['weekly_target']
                            week_achieved_2 += val['weekly_achieved']
                            week_per_achieved_2 += val['percentage_achieved']

                        elif count == 2:
                            week_3 += val['weekly_target']
                            week_achieved_3 += val['weekly_achieved']
                            week_per_achieved_3 += val['percentage_achieved']

                        elif count == 3:
                            week_4 += val['weekly_target']
                            week_achieved_4 += val['weekly_achieved']
                            week_per_achieved_4 += val['percentage_achieved']

                        elif count == 4:
                            week_5 += val['weekly_target']
                            week_achieved_5 += val['weekly_achieved']
                            week_per_achieved_5 += val['percentage_achieved']
                        else:
                            week_6 += val['weekly_target']
                            week_achieved_6 += val['weekly_achieved']
                            week_per_achieved_6 += val['percentage_achieved']

                        sheet.write(row + 2, col + 1, val['weekly_target'], align)
                        sheet.write(row + 2, col + 2, val['weekly_achieved'], achieve_align)
                        sheet.write(row + 2, col + 3, val['percentage_achieved'], percent_format)
                        total += val['weekly_target']
                        count += 1
                        col += 3
                        weekly_achieved_total += val['weekly_achieved']

                    sheet.write(row + 2, col + 1, person['sales_dict']['monthly_target']['monthly_target'],
                                monthly_txt_align)
                    sheet.write(row + 2, col + 2, person['sales_dict']['monthly_target']['monthly_achieved'],
                                monthly_txt_align)
                    monthly_total += person['sales_dict']['monthly_target']['monthly_target']
                    sheet.write(row + 2, col + 3,
                                person['sales_dict']['monthly_target']['monthly_percentage_achieved'],
                                percent_monthly_format)
                    monthly_achieved_total += person['sales_dict']['monthly_target']['monthly_achieved']
                    monthly_per_achieved_total += person['sales_dict']['monthly_target'][
                        'monthly_percentage_achieved']

                    row += 1
            col = 0
            sheet.write(row + 2, col, "TOTAL AMOUNT", total_txt)
            sheet.write(row + 2, col + 1, week_1, total_txt)
            sheet.write(row + 2, col + 2, week_achieved_1, total_txt)
            sheet.write(row + 2, col + 3, week_per_achieved_1, percent_format_total)
            sheet.write(row + 2, col + 4, week_2, total_txt)
            sheet.write(row + 2, col + 5, week_achieved_2, total_txt)
            sheet.write(row + 2, col + 6, week_per_achieved_2, percent_format_total)
            sheet.write(row + 2, col + 7, week_3, total_txt)
            sheet.write(row + 2, col + 8, week_achieved_3, total_txt)
            sheet.write(row + 2, col + 9, week_per_achieved_3, percent_format_total)
            sheet.write(row + 2, col + 10, week_4, total_txt)
            sheet.write(row + 2, col + 11, week_achieved_4, total_txt)
            sheet.write(row + 2, col + 12, week_per_achieved_4, percent_format_total)
            sheet.write(row + 2, col + 13, week_5, total_txt)
            sheet.write(row + 2, col + 14, week_achieved_5, total_txt)
            sheet.write(row + 2, col + 15, week_per_achieved_5, percent_format_total)
            sheet.write(row + 2, col + 16, monthly_total, total_txt_monthly)
            sheet.write(row + 2, col + 17, monthly_achieved_total, total_txt_monthly)
            sheet.write(row + 2, col + 18, monthly_per_achieved_total, monthly_percent_format_total)
            if len(data['form']['week_days']) > 5:
                sheet.write(row + 2, col + 16, week_6, total_txt)
                sheet.write(row + 2, col + 17, week_achieved_6, total_txt)
                sheet.write(row + 2, col + 18, week_per_achieved_6, percent_format_total)
                sheet.write(row + 2, col + 19, monthly_total, total_txt_monthly)
                sheet.write(row + 2, col + 20, monthly_achieved_total, total_txt_monthly)
                sheet.write(row + 2, col + 21, monthly_per_achieved_total, monthly_percent_format_total)

        else:
            sheet.merge_range('A1:A2', 'SALES PERSON ', heading)
            for i in data['form']['week_days']:
                sheet.merge_range(row, col + 1, row, col + 3, i, heading)
                sheet.write(row + 1, col + 1, 'TARGET', heading)
                sheet.write(row + 1, col + 2, 'ACHIEVED', heading)
                sheet.write(row + 1, col + 3, '% ACHIEVED', heading)
                col += 3
                new_col = col
                sheet.set_column(col + 1, col + 3, 18)
                sheet.merge_range(row, col + 1, row, col + 3, 'MONTHLY TOTAL', monthly_txt_align)
                sheet.write(row + 1, col + 1, 'TARGET', monthly_txt_align)
                sheet.write(row + 1, col + 2, 'ACHIEVED', monthly_txt_align)
                sheet.write(row + 1, col + 3, 'ACHIEVED', monthly_txt_align)
                sheet.set_column(col + 4, col + 6, 18)
                sheet.merge_range(row, col + 4, row, col + 6, 'GP TARGET', gp_heading)
                sheet.write(row + 1, col + 4, 'TARGET', gp_heading)
                sheet.write(row + 1, col + 5, 'ACHIEVED', gp_heading)
                sheet.write(row + 1, col + 6, 'ACHIEVED', gp_heading)
                sheet.set_column(0, col, 18)
            week_1 = 0
            week_2 = 0
            week_3 = 0
            week_4 = 0
            week_5 = 0
            week_6 = 0
            week_achieved_1 = 0
            week_achieved_2 = 0
            week_achieved_3 = 0
            week_achieved_4 = 0
            week_achieved_5 = 0
            week_achieved_6 = 0
            week_per_achieved_1 = 0
            week_per_achieved_2 = 0
            week_per_achieved_3 = 0
            week_per_achieved_4 = 0
            week_per_achieved_5 = 0
            week_per_achieved_6 = 0

            monthly_total = 0
            monthly_achieved_total = 0
            monthly_per_achieved_total = 0
            gp_target_total = 0
            gp_achieved_total = 0
            gp_per_achieved_total = 0
            for person in line:

                col = 0
                if person['sales_dict']['year'] == year and person['sales_dict']['month'] == month:

                    sheet.write(row + 2, col, person['sales_dict']['user_name'], user_align)
                    weekly_achieved_total = 0
                    col = 0
                    total = 0
                    count = 0

                    for i in person['sales_dict']['week_number']:
                        key_value = [key for key in i]
                        val = i.get(key_value[0])
                        if count == 0:
                            week_1 += val['weekly_target']
                            week_achieved_1 += val['weekly_achieved']
                            week_per_achieved_1 += val['percentage_achieved']
                        elif count == 1:
                            week_2 += val['weekly_target']
                            week_achieved_2 += val['weekly_achieved']
                            week_per_achieved_2 += val['percentage_achieved']

                        elif count == 2:
                            week_3 += val['weekly_target']
                            week_achieved_3 += val['weekly_achieved']
                            week_per_achieved_3 += val['percentage_achieved']

                        elif count == 3:
                            week_4 += val['weekly_target']
                            week_achieved_4 += val['weekly_achieved']
                            week_per_achieved_4 += val['percentage_achieved']

                        elif count == 4:
                            week_5 += val['weekly_target']
                            week_achieved_5 += val['weekly_achieved']
                            week_per_achieved_5 += val['percentage_achieved']

                        else:
                            week_6 += val['weekly_target']
                            week_achieved_6 += val['weekly_achieved']
                            week_per_achieved_6 += val['percentage_achieved']

                        sheet.write(row + 2, col + 1, val['weekly_target'], align)
                        sheet.write(row + 2, col + 2, val['weekly_achieved'], achieve_align)
                        sheet.write(row + 2, col + 3, val['percentage_achieved'], percent_format)
                        total += val['weekly_target']
                        count += 1
                        col += 3
                        weekly_achieved_total += val['weekly_achieved']

                    sheet.write(row + 2, col + 1, person['sales_dict']['monthly_target']['monthly_target'],
                                monthly_txt_align)
                    sheet.write(row + 2, col + 2, person['sales_dict']['monthly_target']['monthly_achieved'],
                                monthly_txt_align)
                    monthly_total += person['sales_dict']['monthly_target']['monthly_target']
                    sheet.write(row + 2, col + 3,
                                person['sales_dict']['monthly_target']['monthly_percentage_achieved'],
                                percent_monthly_format)
                    monthly_achieved_total += person['sales_dict']['monthly_target']['monthly_achieved']
                    monthly_per_achieved_total += person['sales_dict']['monthly_target'][
                        'monthly_percentage_achieved']

                    sheet.write(row + 2, col + 4, person['sales_dict']['gp_target']['gp_target'], gp_align)
                    sheet.write(row + 2, col + 5, person['sales_dict']['gp_target']['gp_achieved'], gp_align)
                    sheet.write(row + 2, col + 6, person['sales_dict']['gp_target']['gp_percentage_achieved'],
                                percent_format_total)
                    gp_target_total += person['sales_dict']['gp_target']['gp_target']
                    gp_achieved_total += person['sales_dict']['gp_target']['gp_achieved']
                    gp_per_achieved_total += person['sales_dict']['gp_target']['gp_percentage_achieved']
                    row += 1
                col = 0
                sheet.write(row + 2, col, "TOTAL AMOUNT", total_txt)
                sheet.write(row + 2, col + 1, week_1, total_txt)
                sheet.write(row + 2, col + 2, week_achieved_1, total_txt)
                sheet.write(row + 2, col + 3, week_per_achieved_1, percent_format_total)
                sheet.write(row + 2, col + 4, week_2, total_txt)
                sheet.write(row + 2, col + 5, week_achieved_2, total_txt)
                sheet.write(row + 2, col + 6, week_per_achieved_2, percent_format_total)
                sheet.write(row + 2, col + 7, week_3, total_txt)
                sheet.write(row + 2, col + 8, week_achieved_3, total_txt)
                sheet.write(row + 2, col + 9, week_per_achieved_3, percent_format_total)
                sheet.write(row + 2, col + 10, week_4, total_txt)
                sheet.write(row + 2, col + 11, week_achieved_4, total_txt)
                sheet.write(row + 2, col + 12, week_per_achieved_4, percent_format_total)
                sheet.write(row + 2, col + 13, week_5, total_txt)
                sheet.write(row + 2, col + 14, week_achieved_5, total_txt)
                sheet.write(row + 2, col + 15, week_per_achieved_5, percent_format_total)
                sheet.write(row + 2, col + 16, monthly_total, total_txt_monthly)
                sheet.write(row + 2, col + 17, monthly_achieved_total, total_txt_monthly)
                sheet.write(row + 2, col + 18, monthly_per_achieved_total, monthly_percent_format_total)
                sheet.write(row + 2, col + 19, gp_target_total, gp_total_txt)
                sheet.write(row + 2, col + 20, gp_achieved_total, gp_total_txt)
                sheet.write(row + 2, col + 21, gp_per_achieved_total, percent_format_total)
                if len(data['form']['week_days']) > 5:
                    sheet.write(row + 2, col + 16, week_6, total_txt)
                    sheet.write(row + 2, col + 17, week_achieved_6, total_txt)
                    sheet.write(row + 2, col + 18, week_per_achieved_6, percent_format_total)
                    sheet.write(row + 2, col + 19, monthly_total, total_txt_monthly)
                    sheet.write(row + 2, col + 20, monthly_achieved_total, total_txt_monthly)
                    sheet.write(row + 2, col + 21, monthly_per_achieved_total, monthly_percent_format_total)
                    sheet.write(row + 2, col + 22, gp_target_total, gp_total_txt)
                    sheet.write(row + 2, col + 23, gp_achieved_total, gp_total_txt)
                    sheet.write(row + 2, col + 24, gp_per_achieved_total, percent_format_total)

            row += 5
            if self.is_collection:
                sheet.set_row(1, 15)

                sheet.set_column(col + 1, col + 3, 18)
                sheet.merge_range(row, col, row, col + 3, f'COLLECTION TARGET {month_name} {year}', collection_heading)
                sheet.write(row + 1, col, 'SALES REP.', collection_sub_heading)
                sheet.write(row + 1, col + 1, 'TARGET', collection_sub_heading)
                sheet.write(row + 1, col + 2, 'ACHIEVEMENT', collection_sub_heading)
                sheet.write(row + 1, col + 3, '%AGE ACHIEVEMENT', collection_sub_heading)
                total_amount = 0
                total_monthly_target = 0
                vals = 1
                for sale_col in line[0]['sale_collection']:
                    # for sale_col in person['sale_collection']:
                    if sale_col['year'] == year and sale_col['month'] == month:
                        vals += 1
                        sheet.write(row + 2, col, sale_col['user_name'], user_align)
                        sheet.write(row + 2, col + 1, sale_col['monthly_collection_target'], achieve_align)
                        sheet.write(row + 2, col + 2, sale_col['amount'], achieve_align)

                        age_achievement = (sale_col['amount'] / sale_col['monthly_collection_target']) * 100
                        sheet.write(row + 2, col + 3, age_achievement, sale_person_percent_format)
                        total_amount += sale_col['amount']
                        total_monthly_target += sale_col['monthly_collection_target']
                        total_age_achievement = (total_amount / total_monthly_target) * 100

                    row += 1
                if vals == 1:
                    sheet.write(2, col, 'TOTAL AMOUNT', total_bold_heading)
                else:
                    sheet.write(row + 2, col, 'TOTAL AMOUNT', total_bold_heading)
                    sheet.write(row + 2, col + 1, total_monthly_target, total_align)
                    sheet.write(row + 2, col + 2, total_amount, total_align)
                    sheet.write(row + 2, col + 3, total_age_achievement, total_sale_person_percent_format)
