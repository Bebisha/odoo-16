import time
from odoo.tools import float_is_zero
from datetime import date, datetime,timedelta
import calendar
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

from odoo.exceptions import ValidationError
import xlsxwriter
from io import BytesIO

try:
	from base64 import encodebytes
except ImportError:
	from base64 import encodestring as encodebytes

class MonthWiseWizard(models.TransientModel):
    """Overtime wizard."""

    _name = 'monthwise.overtime.wizard'
    _description = 'Statement Wizard'

    @api.model
    def year_selection(self):
        year = 2020  # replace 2000 with your a start year
        year_list = []
        while year != 2051:  # replace 2030 with your end year
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    def get_year(self):
        return str(datetime.now().year)
    def get_month(self):
        return str(calendar.month_name[datetime.now().month])


    def print_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            # 'output_type': self.read()[0]['output_type'][0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Overtime'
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

        bold = workbook.add_format({'bold': True})
        border_text_left = workbook.add_format({'border': 1, 'bg_color': '#afcaf3', 'align': 'left'})
        # , 'bg_color': '#b5c910'
        text_bold = workbook.add_format({'border': 1, 'align': 'left', 'bold': True,'valign': 'top'})

        overtime_sheet = workbook.add_worksheet("Overtime")
        row = 0
        month = str(self.month)
        format_label1 = workbook.add_format(
            {'font_size': 14, 'valign': 'top', 'bold': True, 'left': True, 'right': True})
        overtime_sheet.write(row, 8, "OVER TIME"+" "+month.upper()+"  "+str(self.year), format_label1)
        overtime_sheet.write(row, 9, '', format_label1)
        overtime_sheet.write(row, 10, '', format_label1)
        overtime_sheet.write(row, 11, '', format_label1)
        row += 1
        col = 0
        overtime_sheet.merge_range(row, col, row + 1, col, '', text_bold)
        overtime_sheet.write(row, col, "SNUM" , text_bold)
        col +=1
        overtime_sheet.set_column(col, col, 20)
        overtime_sheet.merge_range(row, col, row + 1, col, '', text_bold)
        overtime_sheet.write(row, col, "NAME OF EMPLOYEE", text_bold)
        col += 1
        overtime_sheet.set_column(col, col, 5)
        overtime_sheet.merge_range(row, col, row + 1, col, '', text_bold)
        overtime_sheet.write(row, col, "DATE", text_bold)
        months = {'January': 1, 'February': 2, 'March': 3, 'April': 4, 'May': 5, 'June': 6, 'July': 7, 'August': 8,
                  'September': 9, 'October': 10, 'November': 11, 'December': 12}
        end = calendar.monthrange(int(self.year), months.get(self.month))
        end_day = end[1]
        s_month = int(months.get(self.month))
        d1 = date(int(self.year),s_month , 1)
        d2 = date(int(self.year),s_month, end_day)
        delta = d2 - d1
        format_label = workbook.add_format(
            {'font_size': 11, 'valign': 'top', 'bold': True, 'left': True, 'right': True, 'text_wrap': True,'border': 1})
        # format_label.set_font_color('red')
        for i in range(delta.days + 1):
            col += 1
            overtime_sheet.set_column(col, col, 10)
            m_date = d1 + timedelta(days=i)
            day = m_date.weekday()
            day_name = calendar.day_abbr[day]
            overtime_sheet.merge_range(row, col, row + 1, col, '', format_label)
            overtime_sheet.write(row, col, str(m_date)+"\n"+str(day_name), format_label)
        col += 1
        not_col = col
        overtime_sheet.merge_range(row, col, row + 1, col, '', format_label)
        overtime_sheet.write(row, col,'NOT', format_label)
        col += 1
        hot_col = col
        overtime_sheet.merge_range(row, col, row + 1, col, '', format_label)
        overtime_sheet.write(row, col,'EOT', format_label)
        employee = self.env['hr.employee'].search([('employee_type_new','=','site')])
        inc=1
        row += 1
        format_content = workbook.add_format(
            {'font_size': 11, 'valign': 'top', 'bold': True, 'text_wrap': True,
             })
        format_content_hot = workbook.add_format(
            {'font_size': 11, 'valign': 'top', 'bold': True, 'text_wrap': True,'bg_color':'#e993ba'
             })
        for emp in employee:
            row+=1
            col = 0
            overtime_sheet.write(row, col, inc, format_content)
            inc += 1
            col += 1
            overtime_sheet.write(row, col, emp.name, format_content)
            col += 2
            overtime = self.env['hr.overtime.attendance'].search([('employee_id','=',emp.id),('date','<=',d2),('date','>=',d1)],order='date asc')
            hotm = 0
            notm = 0
            for ot in overtime:
                ot_date = ot.date
                if ot.overtime_type == 'normal':
                    overtime_sheet.write(row, col+(ot_date.day-1), ot.ot_hour, format_content)
                    notm += ot.ot_hour
                else:
                    overtime_sheet.write(row, col + (ot_date.day - 1), ot.ot_hour, format_content_hot)
                    hotm += ot.ot_hour
            overtime_sheet.write(row, not_col, notm, format_content)
            overtime_sheet.write(row, hot_col, hotm, format_content)




    year = fields.Selection(
    year_selection,
    string="Year",
    default=get_year,
    )
    month = fields.Selection([('January','January'),('February','February'),
                              ('March','March'),('April','April'),('May','May'),
                              ('June','June'),('July','July'),('August','August'),
                              ('September','September'),('October','October'),('November','November'),('December','December')],string="Month",default=get_month)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)