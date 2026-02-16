import calendar
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class HtiReport(models.TransientModel):
    _name = 'hti.report'
    _description = "HTI Report"

    @api.model
    def year_selection(self):
        year = 2010
        year_list = []
        today = datetime.today().year
        while year != today + 1:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))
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
        ('12', 'December')], string='Month', required=True, default=str(datetime.now().month))

    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True, readonly=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def _get_branch_domain(self):
        """methode to get branch domain"""
        company = self.env.company
        branch_ids = self.env.user.branch_ids
        branch = branch_ids.filtered(
            lambda branch: branch.company_id == company)
        return [('id', 'in', branch.ids)]

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                readonly=False, required=True,
                                domain=_get_branch_domain)

    def get_report_lines(self):
        hti_list = []
        if self.branch_id:
            hti_id = self.env['hti.journey'].search(
                [('company_id', '=', self.company_id.id), ('branch_id', '=', self.branch_id.id),
                 ('state', '=', 'done')])
            for hti in hti_id:
                if (hti.date.month == int(self.month)) and (hti.date.year == int(self.year)):
                    date = hti.date
                    customer_name = hti.partner_id.name
                    description = hti.description
                    hti_no = hti.hti_seq
                    amt = hti.grand_total
                    remarks = hti.remarks
                    hti_list.append({
                        'date': date.strftime("%d.%m.%Y"),
                        'customer': customer_name,
                        'description': description,
                        'hti_no': hti_no,
                        'amt': amt,
                        'remarks': remarks
                    })
        else:
            hti_id = self.env['hti.journey'].search(
                [('company_id', '=', self.company_id.id),
                 ('state', '=', 'done')])
            for hti in hti_id:
                if (hti.date.month == int(self.month)) and (hti.date.year == int(self.year)):
                    date = hti.date
                    customer_name = hti.partner_id.name
                    description = hti.description
                    hti_no = hti.hti_seq
                    amt = hti.grand_total
                    remarks = hti.remarks
                    hti_list.append({
                        'date': date.strftime("%d.%m.%Y"),
                        'customer': customer_name,
                        'description': description,
                        'hti_no': hti_no,
                        'amt': amt,
                        'remarks': remarks
                    })
        return hti_list

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('HTI Report')
        heading = workbook.add_format(
            {'bold': True, 'font_size': 13, 'font_color': 'red', 'underline': True, 'valign': 'vcenter',
             'align': 'center',
             'text_wrap': True})
        head_align = workbook.add_format(
            {'font_size': 10, 'font_color': '#31c2ee', 'bold': True, 'valign': 'vcenter', 'align': 'center',
             'border': 1, 'text_wrap': True})
        align_center = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'border': 1,
             'text_wrap': True})
        align_left = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'border': 1,
             'text_wrap': True})
        align_right = workbook.add_format(
            {'font_size': 10, "num_format": "0.000", 'bold': True, 'valign': 'vcenter', 'align': 'right', 'border': 1,
             'text_wrap': True})
        remarks = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'border': 1, 'font_color': '#f82422',
             'text_wrap': True, 'bold': True})
        total_align = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'border': 1, 'font_color': '#f82422',
             'text_wrap': True, 'bold': True, 'bg_color': '#fafd00'})
        total_amt_align = workbook.add_format(
            {'font_size': 10, "num_format": "0.000", 'valign': 'vcenter', 'align': 'right', 'border': 1,
             'font_color': '#f82422',
             'text_wrap': True, 'bold': True})
        sheet.merge_range('A1:G3',
                          "DETAILS OF HTI's FOR THE MONTH OF %s %s." % (calendar.month_abbr[int(self.month)]
                                                                        .upper(), self.year), heading)
        sheet.write('A4', "SL. NO", head_align)
        sheet.write('B4', "DATE", head_align)
        sheet.write('C4', "CUSTOMER'S NAME", head_align)
        sheet.write('D4', "DESCRIPTION", head_align)
        sheet.write('E4', "HTI #", head_align)
        sheet.write('F4', "AMOUNT", head_align)
        sheet.write('G4', "REMARKS ", remarks)
        sheet.set_column(0, 0, 7)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 28)
        sheet.set_column(3, 3, 75)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 15)
        sheet.set_column(6, 6, 30)
        row = 4
        col = 0
        lines = self.get_report_lines()
        count = 0
        total = 0
        if lines:
            for line in lines:
                count += 1
                sheet.write(row, col, count, align_center)
                sheet.write(row, col + 1, line['date'] or '', align_center)
                sheet.write(row, col + 2, line['customer'] or '', align_left)
                sheet.write(row, col + 3, line['description'] or '', align_left)
                sheet.write(row, col + 4, line['hti_no'] or '', align_center)
                sheet.write(row, col + 5, line['amt'] or '', align_right)
                total += line['amt']
                sheet.write(row, col + 6, line['remarks'] or '', align_left)
                row += 1

        sheet.write(row, col, "", align_center)
        sheet.write(row, col + 1, "", align_center)
        sheet.write(row, col + 2, "", align_left)
        sheet.write(row, col + 3, '', align_left)
        sheet.write(row, col + 4, "TOTAL", total_align)
        sheet.write(row, col + 5, total, total_amt_align)
        sheet.write(row, col + 6, "", align_center)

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
        report_name = 'HTI Report'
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
