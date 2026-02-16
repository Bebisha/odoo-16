from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class CashSaleJournalReport(models.Model):
    _name = 'cash.sale.report.wizard'

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string="End Date")
    journal_ids = fields.Many2many('account.journal', 'account_journal_rel', domain=[('type', '=', 'cash')])
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.constrains('start_date', 'end_date')
    def _check_date(self):
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError(_('End date cannot be greater than start date.'))

    def action_button_cash_sale_journal(self):

        data = {
            'form': self.read()[0],
            'values': self.get_report_values(),

        }
        return self.env.ref('kg_reports.template_cash_sale_pdf_report').report_action(None, data=data)

    def get_report_values(self):
        if self.journal_ids:
            journal_ids = self.journal_ids
        else:
            journals = self.env['account.journal'].search([('type', '=', 'cash')])
            journal_ids = journals
        values = []
        opening_bal = 0
        for j in journal_ids:
            domain = [('move_id.state', '=', 'posted')]
            if self.start_date:
                domain.append(('move_id.date', '>=', self.start_date))

            if self.end_date:
                domain.append(('move_id.date', '<=', self.end_date))
            if self.company_id:
                domain.append(('move_id.company_id', '=', self.company_id.id))
            domain.append(('account_id', 'not in',
                           (j.default_account_id.id, self.company_id.account_journal_payment_credit_account_id.id,
                            self.company_id.account_journal_payment_debit_account_id.id)))
            domain.append(('journal_id', '=', j.id))
            # move_lines = self.env['account.move.line'].search(domain, order="create_date asc")
            move_lines = self.env['account.move.line'].search(domain)
            move_lines = move_lines.sorted(key=lambda line: line.move_id.date)

            if move_lines:
                move_lines = move_lines.filtered(lambda line: line.debit != 0 or line.credit != 0)
                domain.pop()
                if self.start_date:
                    prev_move_lines = self.env['account.move.line'].search([('move_id.state', '=', 'posted'),
                                                                            ('journal_id', '=', j.id),
                                                                            ('account_id', '=', j.default_account_id.id),
                                                                            ('move_id.date', '<', self.start_date)])
                    debit_sum = sum(prev_move_lines.mapped('debit'))
                    credit_sum = sum(prev_move_lines.mapped('credit'))
                    opening_bal = sum(prev_move_lines.mapped('balance'))

                vals = {
                    'journal': j.name,
                    'opening_bal': opening_bal,
                    'opening_dr': opening_bal if opening_bal > 0 else 0,
                    'opening_cr': opening_bal if opening_bal < 0 else 0,
                    'closing_bal': 0.00,
                    'account': j.default_account_id.code + '- ' + j.default_account_id.name,
                    'lines': [],
                }

                lines = []
                balance = opening_bal
                for line in move_lines:
                    balance -= line.balance
                    # for rec in line.move_id
                    acc_description = line.account_id.code + ' - ' + line.account_id.name
                    if line.payment_id and line.payment_id.is_internal_transfer:
                        account_id = line.payment_id.destination_journal_id.default_account_id
                        acc_description = account_id.code + ' - ' + account_id.name
                    val = {
                        'date': line.move_id.date,
                        'inv_no': line.move_id.name,
                        'description': line.name,
                        'journal': line.journal_id.name,
                        'account': acc_description,
                        'amount': line.move_id.amount_total_signed,
                        'debit': line.credit,
                        'credit': line.debit,
                        'balance': balance,
                    }
                    lines.append(val)
                vals['closing_bal'] = balance
                vals['lines'] = lines
                values.append(vals)
        return values


    def xlsx_print(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model}}

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Cash Sale Journal Report'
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
        sheet = workbook.add_worksheet('Cash Sale Journal Report')
        bold = workbook.add_format({'bold': True})
        currency_format = workbook.add_format({'num_format': '#,##0.000', 'align': 'right', 'border': 1})
        amount_format = workbook.add_format({'num_format': '#,##0.000', 'align': 'right', })
        date_style = workbook.add_format(
            {'align': 'center', 'font_size': '12px', 'num_format': 'dd-MMM-yy',
             'valign': 'vcenter', 'border':1})
        left_align = workbook.add_format({'font_size': '10px', 'align': 'left', 'border':1})
        heading = workbook.add_format(
            {'font_size': '17px', 'align': 'center', 'valign': 'vcenter', 'bold': True,
             'bg_color': 'white'})

        sheet.set_column(0, 0, 12)
        sheet.set_column(1, 1, 18)
        sheet.set_column(2, 2, 60)
        sheet.set_column(3, 6, 10)
        sheet.merge_range('A2:F3', 'Cash Sale Journal Report', heading)

        sheet.write('A6', 'From:', bold)
        sheet.write('B6', str(self.start_date))
        sheet.write_rich_string('C6', bold, 'To: ', str(self.end_date))

        row = 7
        for val in self.get_report_values():
            total_debit = 0
            total_credit = 0
            sheet.write(row, 0, 'Journal:', bold)
            sheet.write(row, 1, val['journal'])
            sheet.write_rich_string(row, 2, bold, 'Account: ', val['account'])
            sheet.write(row, 3, 'Currency:', bold)
            sheet.write(row, 4, self.env.company.currency_id.name)
            row += 2

            sheet.write(row, 0, 'Invoice Date', bold)
            sheet.write(row, 1, 'Invoice No.', bold)
            sheet.write(row, 2, 'Narration', bold)
            sheet.write(row, 3, 'Debit', bold)
            sheet.write(row, 4, 'Credit', bold)
            sheet.write(row, 5, 'Balance', bold)
            row += 1

            sheet.write(row, 2, 'Opening Balance', bold)
            sheet.write(row, 3, val['opening_dr'] if val['opening_dr'] else '', currency_format)
            sheet.write(row, 4, val['opening_cr'] if val['opening_cr'] else '', currency_format)
            sheet.write(row, 5, val['opening_bal'] if val['opening_bal'] else '', currency_format)
            total_debit += val['opening_dr']
            total_credit += val['opening_cr']
            row += 1

            for line in val['lines']:
                sheet.set_row(row, 35)
                sheet.write(row, 0, line['date'], date_style)
                sheet.write(row, 1, line['inv_no'], left_align)
                account = line['account'] if line['account'] else ''
                desc = line['description'] if line['description'] else ''
                sheet.write(row, 2, account + "\n" + desc, left_align)
                sheet.write(row, 3, line['debit'] if line['debit'] else '', currency_format)

                sheet.write(row, 4, line['credit'] if line['credit'] else '', currency_format)
                sheet.write(row, 5, line['balance'] if line['balance'] else '', currency_format)
                total_debit += line['debit']
                total_credit += line['credit']
                row += 1

            sheet.write(row, 2, 'Total', bold)
            sheet.write(row, 3, total_debit if total_debit else '', amount_format)
            sheet.write(row, 4, total_credit if total_credit else '', amount_format)
            row += 2

            sheet.write(row, 2, 'Closing Balance', bold)
            sheet.write(row, 3, val['closing_bal'] if val['closing_bal'] else '', amount_format)
            row += 2