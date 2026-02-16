import xlsxwriter
from datetime import datetime
from odoo import fields, models, api, _
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class NetBalanceAgeingReport(models.TransientModel):
    _name = 'donation.details.wizard'

    partner_id = fields.Many2one('res.partner', string="Partner")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="company")
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def print_donation_details(self):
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
        domain = [('state', '=', 'confirm')]
        if self.partner_id:
            domain.append(('partner_id', '=', self.partner_id.id))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        if self.start_date:
            domain.append(('date', '>=', self.start_date))
        if self.end_date:
            domain.append(('date', '<=', self.end_date))
        donations = self.env['donation.request'].search(domain)

        sheet = workbook.add_worksheet("Donation Details")
        sheet.set_column(0, 0, 3)
        sheet.set_column(1, 1, 7)
        sheet.set_column(2, 2, 22)
        sheet.set_column(3, 3, 18)
        sheet.set_column(4, 5, 20)
        sheet.set_row(9, 35)
        sheet.set_row(5, 20)
        date_style = workbook.add_format(
            {'align': 'left', 'font_size': '10px', 'num_format': 'dd-mm-yyyy'})

        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'vcenter', 'align': 'center', 'border': 1, 'bold': True, 'text_wrap': True})
        head = workbook.add_format({'align': 'center', 'bold': True, 'font_size': '15px', 'font_color': 'black'})
        sub_head = workbook.add_format({'align': 'center', 'bold': True, 'font_size': '12px', 'font_color': 'black'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'border': 1, })
        borderless_txt = workbook.add_format({'align': 'center', 'font_size': '10px'})
        txt_left = workbook.add_format({'align': 'left', 'font_size': '10px', })
        sheet.merge_range('B4:G5', 'Sheikh Hamed Hamood Hamed Al Ghafri', head)
        sheet.merge_range('B6:G6', 'DONATION FOR OMANI', sub_head)
        if self.company_id:
            sheet.merge_range(7, 2, 7, 3, '%s %s' % ("Location : ", self.company_id.name), txt_left)

        sheet.write(7, 4, 'Period/Month & Year :', borderless_txt)
        if self.start_date and self.end_date:
            sheet.merge_range(7, 5, 7, 6, '%s - %s' % (self.start_date, self.end_date), date_style)
        elif self.start_date:
            sheet.write(7, 5, self.start_date, date_style)
        elif self.end_date:
            sheet.write(7, 5, self.end_date, date_style)

        sheet.write(9, 1, 'Sl.No', heading)
        sheet.write(9, 2, 'Name of employee', heading)
        sheet.write(9, 3, 'Amount', heading)
        sheet.write(9, 4, 'Bank Name', heading)
        sheet.write(9, 5, 'Bank Account No', heading)
        sheet.write(9, 6, 'Signature', heading)
        row = 10
        sl_no = 1
        total_amount = 0
        for donation in donations:
            sheet.write(row, 1, sl_no, txt)
            sheet.write(row, 2, donation.partner_id.name or '', txt)
            sheet.write(row, 3, donation.donation_amount or '', txt)
            total_amount += donation.donation_amount
            sheet.write(row, 4, donation.journal_id.bank_id.name or '', txt)
            sheet.write(row, 5, donation.journal_id.bank_account_id.acc_number or '', txt)
            sheet.write(row, 6, '', txt)

            row += 1
            sl_no += 1
        amount_in_words = str(self.company_id.currency_id.amount_to_text(total_amount))
        sheet.merge_range(row, 1, row, 2, 'Total', heading)
        sheet.merge_range(row + 1, 1, row + 1, 6, amount_in_words, txt)
        sheet.write(row, 3, total_amount, heading)
        workbook.close()
