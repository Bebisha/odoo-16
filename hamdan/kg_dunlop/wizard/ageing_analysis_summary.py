# -*- coding: utf-8 -*-
import base64
import io
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo import fields, models, api

import xlsxwriter
from io import BytesIO

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class AgeingAnalysisSummary(models.TransientModel):
    _name = "ageing.analysis.summary"
    _description = "Ageing Analysis Summary"

    date = fields.Date("Date", required=True)
    partner_id = fields.Many2one('res.partner', "Business Partner Group")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', 'Sales Rep')
    show_user = fields.Boolean('Show Sales Rep', default=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.model
    def get_lines(self, form):
        res = []
        move_obj = self.env.get('account.move')

        if form.get('partner_id') and not form.get('user_id'):
            domain = [('partner_id', '=', self.partner_id.id), ('company_id', '=', self.company_id.id),
                      ('payment_state', '=', 'not_paid'),
                      ('move_type', '=', 'out_invoice')]

        elif form.get('user_id') and not form.get('partner_id'):
            domain = [('invoice_user_id', '=', self.user_id.id), ('company_id', '=', self.company_id.id),
                      ('move_type', '=', 'out_invoice')]

        elif form.get('partner_id') and form.get('user_id'):
            domain = [('partner_id', '=', self.partner_id.id), ('invoice_user_id', '=', self.user_id.id),
                      ('company_id', '=', self.company_id.id)]

        else:
            domain = [('company_id', '=', self.company_id.id),
                      ('payment_state', '=', 'not_paid')]

        unique_partner_user = {}
        invoices = move_obj.search(domain)
        for invoice in invoices:
            if invoice.partner_id and invoice.invoice_user_id:
                partner_user = (invoice.partner_id.id, invoice.invoice_user_id.id)
                amount = invoice.amount_total

                if partner_user in unique_partner_user:
                    unique_partner_user[partner_user] += amount
                else:
                    unique_partner_user[partner_user] = amount

        for (partner_id, user_id), total_amount in unique_partner_user.items():
            move_dict = {
                'partner_name': self.env['res.partner'].browse(partner_id).name,
                'partner_id': self.env['res.partner'].browse(partner_id).id,
                'user_name': self.env['res.users'].browse(user_id).name,
            }
            payments = self.env['account.payment'].search([('partner_id', '=', int(move_dict['partner_id']))])
            payment_tot = 0
            for payment in payments:
                if not payment.is_reconciled:
                    payment_tot += payment.amount
            move_dict.update({
                'payment_tot': payment_tot
            })
            sum_total = 0
            for data in range(0, 8):
                total_amount = 0
                if form.get(str(data)):
                    start_date = form.get(str(data)).get('start')
                    stop_date = form.get(str(data)).get('stop')

                    if not start_date:
                        domain = [('invoice_date', '<=', stop_date), ('partner_id', '=', partner_id),
                                  ('invoice_user_id', '=', user_id), ('move_type', '=', 'out_invoice'),
                                  ('company_id', '=', self.company_id.id),
                                  ('payment_state', '=', 'not_paid')]
                    else:
                        domain = [('invoice_date', '<=', stop_date), ('invoice_date', '>=', start_date),
                                  ('partner_id', '=', partner_id), ('move_type', '=', 'out_invoice'),
                                  ('company_id', '=', self.company_id.id),
                                  ('invoice_user_id', '=', user_id),
                                  ('payment_state', '=', 'not_paid')]
                    for account_move in move_obj.search(domain):
                        total_amount += account_move.amount_total

                    move_dict[str(data)] = total_amount
                sum_total += total_amount
            move_dict.update({'open_amount': sum_total})
            res.append(move_dict)
        return res

    def print_ageing_analysis_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {
            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }

        start = data['form']['date']
        date = {}
        period_length = 30
        for i in range(8)[::-1]:
            stop = start - relativedelta(days=period_length)
            date[str(i)] = {
                'name': (i != 0 and (str((8 - (i + 1)) * period_length + 1) + '-' + str((8 - i) * period_length))),
                'stop': start.strftime('%Y-%m-%d'),
                'start': (i != 0 and stop.strftime('%Y-%m-%d')),
            }
            start = stop - relativedelta(days=1)
        data['form'].update(date)
        end_day = date['1'].get('stop')
        end_date_str = date['7'].get('stop')
        end_date_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        end_day_date = datetime.strptime(end_day, '%Y-%m-%d').date()
        end_date = end_date_date - timedelta(days=365)
        delta = end_day_date - end_date
        number_of_days = delta.days
        last_dates = {}
        period = number_of_days
        last_start_date = end_day_date
        for j in range(2)[::-1]:
            last_stop_date = last_start_date - relativedelta(days=period)
            last_dates[str(j)] = {
                'name': (j != 0 and (str((2 - (j + 1)) * period + 182) + '-' + '365') or (
                        '>' + '365')),
                'stop': last_start_date.strftime('%Y-%m-%d'),
                'start': (j != 0 and last_stop_date.strftime('%Y-%m-%d')),
            }
            last_start_date = last_stop_date - relativedelta(days=1)
        date.update(last_dates)
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Ageing Analysis Summary Report'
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
        sheet = workbook.add_worksheet('Ageing Analysis Summary')
        date = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'num_format': 'dd-mmm-yy', 'bg_color': 'white'})
        total_align = workbook.add_format(
            {'font_size': '10px', 'text_wrap': True, 'align': 'right', 'border': 1, 'bold': True})
        table_head = workbook.add_format(
            {'font_size': '10px', 'text_wrap': True, 'align': 'center', 'border': 1, 'bold': True})
        table_value = workbook.add_format(
            {'font_size': '10px', 'text_wrap': True, 'align': 'center', 'border': 1})
        table_value_left = workbook.add_format(
            {'font_size': '10px', 'text_wrap': True, 'align': 'left', 'border': 1})
        table_value_right = workbook.add_format(
            {'font_size': '10px', 'text_wrap': True, 'align': 'right', 'border': 1})
        cell_format = workbook.add_format({'font_size': '10px', 'bold': True, 'bg_color': 'white', })
        heading = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '13px', 'valign': 'vcenter', 'bg_color': 'white'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '15px', 'valign': 'vcenter', 'bg_color': 'white'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px'})
        plane = workbook.add_format({'bg_color': 'white', })

        product_image = io.BytesIO(base64.b64decode(self.company_id.logo))
        sheet.insert_image(1, 1, "image.png", {'image_data': product_image, 'x_scale': 0.4, 'y_scale': 0.3})

        sheet.merge_range('A1:A12', '', plane)
        sheet.merge_range('N1:N12', '', plane)
        sheet.merge_range('B1:M1', '', plane)
        sheet.merge_range('B6:C6', '', plane)
        sheet.merge_range('B2:M2', '', plane)
        sheet.merge_range('B3:M3', '', plane)
        sheet.merge_range('B5:M5', '', plane)
        sheet.merge_range('B11:M12', '', plane)
        sheet.merge_range('D6:M10', '', plane)
        sheet.merge_range('E2:J2', 'HTG-Dunlop', head)
        sheet.merge_range('B4:M4', 'AGEING ANALYSIS SUMMARY', heading)
        sheet.write('B7', 'Date:', cell_format)
        sheet.write('C7', data['form']['date'], date)
        sheet.write('B8', 'Business Partner Group:', cell_format)
        if data['form']['partner_id']:
            sheet.write('C8', data['form']['partner_id'][1] or '', txt)
        else:
            sheet.write('C8', '', plane)
        sheet.write('B9', 'Activity:', cell_format)
        sheet.write('C9', '', plane)
        sheet.write('B10', 'Sales Rep:', cell_format)
        if data['form']['user_id']:
            sheet.write('C10', data['form']['user_id'][1], txt)
        else:
            sheet.write('C10', '', plane)
        sheet.set_row(1, 35)
        sheet.set_row(12, 30)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 10)

        lines = self.get_lines(data['form'])
        if lines:
            row = 6
            col = 0
            first_total = 0
            sec_total = 0
            third_total = 0
            four_total = 0
            five_total = 0
            six_total = 0
            seven_total = 0
            eight_total = 0
            payment_tot_total = 0
            open_total_total = 0

            for line in lines:
                sheet.write(12, col + 1, 'Business Partner', table_head)
                sheet.write(12, col + 2, 'Sales Rep', table_head)
                sheet.write(12, col + 3, '0-30 Days', table_head)
                sheet.write(12, col + 4, '31-60 Days', table_head)
                sheet.write(12, col + 5, '61-90 Days', table_head)
                sheet.write(12, col + 6, '91-120 Days', table_head)
                sheet.write(12, col + 7, '121-150 Days', table_head)
                sheet.write(12, col + 8, '151-180 Days', table_head)
                sheet.write(12, col + 9, '181-365 Days', table_head)
                sheet.write(12, col + 10, '>365 Days', table_head)
                sheet.write(12, col + 11, 'Pre- payment', table_head)
                sheet.write(12, col + 12, 'Open Amt', table_head)

                sheet.write(row + 7, col, '', plane)
                sheet.write(row + 7, col + 1, line['partner_name'], table_value_left)
                sheet.write(row + 7, col + 2, line['user_name'] or '', table_value_left)
                sheet.write(row + 7, col + 3, line['7'] or '', table_value)
                sheet.write(row + 7, col + 4, line['6'] or '', table_value)
                sheet.write(row + 7, col + 5, line['5'] or '', table_value)
                sheet.write(row + 7, col + 6, line['4'] or '', table_value)
                sheet.write(row + 7, col + 7, line['3'] or '', table_value)
                sheet.write(row + 7, col + 8, line['2'] or '', table_value)
                sheet.write(row + 7, col + 9, line['1'] or '', table_value)
                sheet.write(row + 7, col + 10, line['0'] or '', table_value)
                sheet.write(row + 7, col + 11, line['payment_tot'], table_value)
                sheet.write(row + 7, col + 12, line['open_amount'], table_value_right)
                sheet.write(row + 7, col + 13, '', plane)
                first_total += line['7']
                sec_total += line['6']
                third_total += line['5']
                four_total += line['4']
                five_total += line['3']
                six_total += line['2']
                seven_total += line['1']
                eight_total += line['0']
                payment_tot_total += line['payment_tot']
                open_total_total += line['open_amount']

                row += 1
            sheet.merge_range(row + 7, col + 1, row + 7, col + 2, 'TOTAL', total_align)
            sheet.write(row + 7, col + 3, first_total, table_value)
            sheet.write(row + 7, col + 4, sec_total, table_value)
            sheet.write(row + 7, col + 5, third_total, table_value)
            sheet.write(row + 7, col + 6, four_total, table_value)
            sheet.write(row + 7, col + 7, five_total, table_value)
            sheet.write(row + 7, col + 8, six_total, table_value)
            sheet.write(row + 7, col + 9, seven_total, table_value)
            sheet.write(row + 7, col + 10, eight_total, table_value)
            sheet.write(row + 7, col + 11, payment_tot_total, table_value)
            sheet.write(row + 7, col + 12, open_total_total, table_value_right)
            sheet.write(row + 7, col + 13, '', head)
            sheet.merge_range(row + 8, col + 0, row + 8, col + 13, '', plane)
            sheet.set_row(row + 8, 200)
