# -*- coding: utf-8 -*-

import time
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

import xlsxwriter
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero


class AccountAgedTrialBalance(models.TransientModel):
    _name = 'account.aged.trial.balance'
    _inherit = 'account.common.partner.report'
    _description = 'Account Aged Trial balance Report'

    period_length = fields.Integer(string='Period Length (days)', required=True, default=30)
    period_limit = fields.Integer(string='Period Limit (days)', required=True, default=360)
    journal_ids = fields.Many2many('account.journal', string='Journals', required=True)
    date_from = fields.Date(default=lambda *a: time.strftime('%Y-%m-%d'))
    sales_ids = fields.Many2many('res.users', string='Sales Person', )
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def _get_report_data(self, data):
        self = self.sudo()
        date_from = self.date_from
        period_limit = self.period_limit
        period_length = self.period_length

        periods = {}
        start = datetime.strptime(str(date_from), "%Y-%m-%d")
        date_from = datetime.strptime(str(date_from), "%Y-%m-%d").date()
        # num_ranges = period_limit // period_length
        num_ranges = 8
        target_move = self.target_move
        if self.result_selection == 'customer':
            account_type = ['asset_receivable']
        elif self.result_selection == 'supplier':
            account_type = ['liability_payable']
        else:
            account_type = ['asset_receivable', 'liability_payable']
        partner_ids = self.partner_ids.ids
        sale_ids = self.sales_ids.ids
        if sale_ids:
            partner_ids = self.env['res.partner'].search([('user_id', 'in', sale_ids)]).ids
        # num_ranges_1 = num_ranges + 1

        custom_periods = [30, 30, 30, 30, 60, 185, 365]
        # num_ranges = len(custom_periods)

        if not data['form']['date_from']:
            raise UserError(_('You must set a start date.'))

        start = data['form']['date_from']
        num_ranges = len(custom_periods)
        a = {}
        current_start = 1

        for i in range(num_ranges + 1):
            period_length = custom_periods[i] if i < num_ranges else sum(custom_periods)
            stop = start - relativedelta(days=period_length) if i < num_ranges else start

            period_name = f"{current_start}-{current_start + period_length - 1}"
            period_stop = (start - relativedelta(days=1)).strftime('%Y-%m-%d') if i != 0 else start

            if i == 0:
                period_name = f"0-{current_start + period_length - 1}"
            if i == num_ranges:
                period_name = f">{sum(custom_periods)}"
                period_stop = False

            periods[str(i)] = {
                'name': period_name,
                'stop': period_stop,
                'start': stop.strftime('%Y-%m-%d'),
            }

            current_start += period_length
            start = stop

        res = []
        total = []
        cr = self.env.cr
        user_company = self.env.user.company_id
        user_currency = user_company.currency_id
        company_ids = self._context.get('company_ids') or [user_company.id]
        move_state = ['draft', 'posted']
        date = self._context.get('date') or fields.Date.today()
        company = self.env['res.company'].browse(self._context.get('company_id')) or self.env.company
        list__ = [company.id]

        if target_move == 'posted':
            move_state = ['posted']
        arg_list = (tuple(move_state), tuple(account_type))

        reconciliation_clause = '(l.reconciled IS FALSE)'

        cr.execute('SELECT debit_move_id, credit_move_id FROM account_partial_reconcile where max_date > %s',
                   (date_from,))

        reconciled_after_date = []
        for row in cr.fetchall():
            reconciled_after_date += [row[0], row[1]]
        if reconciled_after_date:
            reconciliation_clause = '(l.reconciled IS FALSE OR l.id IN %s)'
            arg_list += (tuple(reconciled_after_date),)
        # cr.execute('SELECT user_id FROM res_partner ')
        # sales_person = ''
        # if sale_ids:
        #     sales_person = ' l.partner_id IN (SELECT id FROM res_partner WHERE user_id IN %s)'
        #     arg_list += (tuple(sale_ids),)
        arg_list += (date_from, tuple(list__))
        query = '''
                   SELECT DISTINCT l.partner_id, UPPER(res_partner.name)
                   FROM account_move_line AS l left join res_partner on l.partner_id = res_partner.id, account_account, account_move am
                   WHERE (l.account_id = account_account.id)
                       AND (l.move_id = am.id)
                       AND (am.state IN %s)
                       AND (account_account.account_type IN %s)
                       AND ''' + reconciliation_clause + ''' 
                       AND (l.date <= %s)
                       AND l.company_id IN %s
                   ORDER BY UPPER(res_partner.name)'''
        cr.execute(query, arg_list)
        partners = cr.dictfetchall()
        # put a total of 0
        for i in range(num_ranges + 2):
            total.append(0)

        if not partner_ids:
            partner_ids = [partner['partner_id'] for partner in partners if partner['partner_id']]
        lines = dict((partner['partner_id'] or False, []) for partner in partners)
        if not partner_ids:
            return [], [], {}

        # This dictionary will store the not due amount of all partners
        undue_amounts = {}
        unallocated_payment = {}
        unallocated_prepayment = {}
        query = '''SELECT l.id
                       FROM account_move_line AS l, account_account, account_move am
                       WHERE (l.account_id = account_account.id) AND (l.move_id = am.id)
                           AND (am.state IN %s)
                           AND (account_account.account_type IN %s)
                           AND (COALESCE(l.date,l.date_maturity) <= %s)
                           AND ((l.partner_id IN %s) OR (l.partner_id IS NULL))
                       AND (l.date <= %s)
                       AND l.company_id IN %s'''

        cr.execute(query, (tuple(move_state), tuple(account_type), date_from,
                           tuple(partner_ids), date_from, tuple(list__),))
        aml_ids = cr.fetchall()
        aml_ids = aml_ids and [x[0] for x in aml_ids] or []
        for line in self.env['account.move.line'].browse(aml_ids):
            partner_id = line.partner_id.id or False
            if partner_id not in undue_amounts:
                undue_amounts[partner_id] = 0.0
            if partner_id not in unallocated_payment:
                unallocated_payment[partner_id] = 0.0
            line_amount = line.company_id.currency_id._convert(line.balance,
                                                               user_currency,
                                                               company, date)
            if user_currency.is_zero(line_amount):
                continue
            if line.move_id.payment_id:
                unallocated_payment[partner_id] += line.amount_residual
            for partial_line in line.matched_debit_ids:
                if partial_line.max_date <= date_from:
                    line_currency = partial_line.company_id.currency_id
                    line_amount += line_currency._convert(partial_line.amount,
                                                          user_currency,
                                                          company, date)
            for partial_line in line.matched_credit_ids:
                if partial_line.max_date <= date_from:
                    line_currency = partial_line.company_id.currency_id
                    line_amount -= line_currency._convert(partial_line.amount,
                                                          user_currency,
                                                          company, date)

            if not self.env.user.company_id.currency_id.is_zero(line_amount):
                undue_amounts[partner_id] += line_amount
                lines[partner_id].append({
                    'line': line,
                    'amount': line_amount,
                    'period': num_ranges + 1,
                })

        query = '''SELECT l.id
                                       FROM account_move_line AS l, account_account, account_move am
                                       WHERE (l.account_id = account_account.id) AND (l.move_id = am.id)
                                           AND (am.state IN %s)
                                           AND (account_account.account_type = 'asset_prepayments')
                                           AND (COALESCE(l.date,l.date_maturity) <= %s)
                                           AND ((l.partner_id IN %s) OR (l.partner_id IS NULL))
                                       AND (l.date <= %s)
                                       AND l.company_id IN %s'''

        cr.execute(query, (tuple(move_state), date_from,
                           tuple(partner_ids), date_from, tuple(list__),))
        prepay_ids = cr.fetchall()
        print("prepay_ids", prepay_ids)

        prepay_ids = prepay_ids and [x[0] for x in prepay_ids] or []
        for line in self.env['account.move.line'].browse(prepay_ids):
            partner_id = line.partner_id.id or False
            if partner_id not in unallocated_prepayment:
                unallocated_prepayment[partner_id] = 0.0
            line_amount = line.company_id.currency_id._convert(line.balance,
                                                               user_currency,
                                                               company, date)
            if user_currency.is_zero(line_amount):
                continue
            if line.move_id.payment_id:
                unallocated_prepayment[partner_id] += line.balance
        print("unallocated_prepayment", unallocated_prepayment)

        # Use one query per period and store results in history (a list variable)
        # Each history will contain: history[1] = {'<partner_id>': <partner_debit-credit>}
        history = []
        for i in range(num_ranges + 1):
            # if sale_ids:
            #     partner_ids = self.env['res.partner'].search([('user_id', 'in', sale_ids)]).ids
                # if not partner_ids:
                #     partner_ids = [None]
            args_list = (tuple(move_state), tuple(account_type), tuple(partner_ids),)
            dates_query = '(COALESCE(l.date,l.date_maturity)'
            sales_person = 'l.partner_id IN (SELECT id FROM res_partner WHERE user_id IS NULL)'

            if periods[str(i)]['start'] and periods[str(i)]['stop']:
                dates_query += ' BETWEEN %s AND %s)'
                args_list += (periods[str(i)]['start'], periods[str(i)]['stop'])
            elif periods[str(i)]['start']:
                dates_query += ' <= %s)'
                args_list += (periods[str(i)]['start'],)
            else:
                dates_query += ' <= %s)'
                args_list += (periods[str(i)]['stop'],)
            # if sale_ids:
            #     partner_ids = self.env['res.partner'].search([('user_id', 'in', sale_ids)]).ids
            #     if partner_ids:
            #         sales_person = ' l.partner_id IN %s'
            #         args_list += (tuple(partner_ids),)
                # sales_person = ' l.partner_id IN (SELECT id FROM res_partner WHERE user_id IN %s)'
                # args_list += (tuple(sale_ids),)
            args_list += (date_from, tuple(list__))

            query = '''SELECT l.id
                           FROM account_move_line AS l, account_account, account_move am
                           WHERE (l.account_id = account_account.id) AND (l.move_id = am.id)
                               AND (am.state IN %s)
                               AND (account_account.account_type IN %s)
                               AND (l.partner_id IN %s)
                               AND ''' + dates_query + '''
                           AND (l.date <= %s)
                           AND l.company_id IN %s
                           '''
            cr.execute(query, args_list)
            partners_amount = {}
            aml_ids = cr.fetchall()
            aml_ids = aml_ids and [x[0] for x in aml_ids] or []
            for line in self.env['account.move.line'].browse(aml_ids):
                partner_id = line.partner_id.id or False
                if partner_id not in partners_amount:
                    partners_amount[partner_id] = 0.0
                line_currency_id = line.company_id.currency_id
                line_amount = line_currency_id._convert(line.balance, user_currency, company, date)
                if user_currency.is_zero(line_amount):
                    continue
                if line.move_id.payment_id:
                    continue
                for partial_line in line.matched_debit_ids:
                    if partial_line.max_date <= date_from:
                        line_currency_id = partial_line.company_id.currency_id
                        line_amount += line_currency_id._convert(
                            partial_line.amount, user_currency, company, date)
                for partial_line in line.matched_credit_ids:
                    if partial_line.max_date <= date_from:
                        line_currency_id = partial_line.company_id.currency_id
                        line_amount -= line_currency_id._convert(
                            partial_line.amount, user_currency, company, date)
                if not self.env.user.company_id.currency_id.is_zero(line_amount):
                    partners_amount[partner_id] += line_amount
                    lines[partner_id].append({
                        'line': line,
                        'amount': line_amount,
                        'period': i + 1,
                    })
            history.append(partners_amount)
        total_open_amount = 0.0
        total_prepayment_amount = 0.0
        for partner in partners:

            if partner['partner_id'] is None:
                partner['partner_id'] = False
            at_least_one_amount = False
            values = {}
            undue_amt = 0.0
            open_amount = 0.0
            open_prepay_amount = 0.0
            if partner['partner_id'] in undue_amounts:  # Making sure this partner actually was found by the query
                undue_amt = undue_amounts[partner['partner_id']]
                total[num_ranges + 1] = total[num_ranges + 1]

            if partner['partner_id'] in unallocated_payment:  # Making sure this partner actually was found by the query
                open_amount = unallocated_payment[partner['partner_id']] if partner['partner_id'] else 0
                total[num_ranges + 1] = total[num_ranges + 1]
            if partner['partner_id'] in unallocated_prepayment:
                open_prepay_amount = unallocated_prepayment[partner['partner_id']] if partner['partner_id'] else 0
                total[num_ranges + 1] = total[num_ranges + 1]
            print('open_prepay_amount', open_prepay_amount)
            total_open_amount += open_amount
            total_prepayment_amount += open_prepay_amount
            values['direction'] = undue_amt
            values['open_amount'] = open_amount
            values['open_prepay_amount'] = open_prepay_amount
            if not float_is_zero(values['direction'], precision_rounding=self.env.user.company_id.currency_id.rounding):
                at_least_one_amount = True

            for i in range(num_ranges + 1):
                during = False
                if partner['partner_id'] in history[i]:
                    during = [history[i][partner['partner_id']]]
                # Adding counter
                if partner['partner_id']:
                    total[i] = total[i] + (during and during[0] or 0)
                values[str(i)] = during and during[0] or 0.0
                if not float_is_zero(values[str(i)],
                                     precision_rounding=self.env.user.company_id.currency_id.rounding):
                    at_least_one_amount = True

            # values['total'] = sum([values['direction']]
            if partner['partner_id']:
                values['total'] = sum([values[str(i)] for i in range(num_ranges + 1)])
                # values['total'] += values['direction']
            ## Add for total

            values['partner_id'] = partner['partner_id']

            # for rec in values['partner_id']:
            browsed_partner = self.env['res.partner'].browse(values['partner_id']).user_id.name

            # if partner['partner_id']:
            browsed_partner = self.env['res.partner'].sudo().browse(partner['partner_id'])
            values['name'] = browsed_partner.name and len(
                browsed_partner.name) >= 45 and browsed_partner.name[
                                                0:40] + '...' or browsed_partner.name
            values['trust'] = browsed_partner.trust
            values['sales'] = browsed_partner.user_id.name or " "
            values['categ'] = browsed_partner.group_id.name or " "
            # else:
            #     values['name'] = _('Unknown Partner')
            #     values['trust'] = False
            #     values['sales'] = 'Unknown Partner'

            if at_least_one_amount or (self._context.get('include_nullified_amount') and lines[partner['partner_id']]):
                if values['name']:
                    res.append(values)

        val = {}
        data = self.pre_print_report(data)
        data['form'].update(self.read(['period_length'])[0])
        data['form'].update(self.read(['period_limit'])[0])

        if not data['form']['date_from']:
            raise UserError(_('You must set a start date.'))

        start = data['form']['date_from']
        a = {}
        current_start = 1

        for i in range(num_ranges + 1):
            period_length = custom_periods[i] if i < num_ranges else sum(custom_periods)
            stop = start - relativedelta(days=period_length - 1)

            period_name = f"{current_start}-{current_start + period_length - 1}"
            period_stop = (start - relativedelta(days=1)).strftime('%Y-%m-%d')

            if i == 0:
                period_name = f"0-{current_start + period_length - 1}"
            if i == num_ranges:
                period_name = f">{sum(custom_periods)}"

            val[str(i)] = {
                'name': period_name,
                'stop': period_stop,
                'start': (i != 0 and stop.strftime('%Y-%m-%d') or False),
            }

            current_start += period_length
            start = stop
        data['form'].update(val)
        sum_tot = sum(total)
        total.insert(0, sum_tot)

        a = {
            'data': data,
            'res': res,
            'total': total,
            'total_open_amount': total_open_amount,
            'total_prepayment_amount': total_prepayment_amount,
            'lines': lines,
            'num_ranges': num_ranges,
            'target_move': target_move,
            'date_from': date_from,
            'period_length': period_length,
            'result_selection': self.result_selection}
        return a

    def _print_report(self, a):
        data = self._get_report_data(a)

        return self.env.ref('accounting_pdf_reports.action_report_aged_partner_balance'). \
            with_context(landscape=False).report_action(self, data=data)

    def generate_report_xl(self, workbook, a, objs=None):
        # a = self.env['report.accounting_pdf_reports.report_agedpartnerbalance']._get_report_values(docids=docids)
        data = self._get_report_data(a)
        sheet = workbook.add_worksheet("Ageing report")

        head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 20
        })

        sub_head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 15,
            'valign': 'vcenter'
        })

        text_1 = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 10,
            'valign': 'vcenter',
            'border': 1,
        })

        bold = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 9,
            'border': 1,
        })

        date_style = workbook.add_format({
            'align': 'center',
            'font_size': 9,
            'bold': True,
            'num_format': 'dd/mm/yyyy',
            'valign': 'vcenter',
            'border': 1,
        })

        text = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'border': 1
        })
        left_align = workbook.add_format({
            'align': 'left',
            'font_size': 10,
            'border': 1
        })
        sheet.merge_range('A1:P4', 'Aged Partner Balance', sub_head)
        sheet.merge_range('A5:K8', '', sub_head)
        sheet.merge_range('L5:N5', 'Start Date:', text_1)
        sheet.merge_range('O5:P5', self.date_from, date_style)
        sheet.merge_range('L6:N6', 'Partners', text_1)
        sheet.merge_range('O6:P6', self.result_selection, bold)
        sheet.merge_range('L7:N7', 'Period length', text_1)
        sheet.merge_range('O7:P7', '', bold)
        sheet.merge_range('L8:N8', 'Target Moves', text_1)
        sheet.merge_range('O8:P8', self.target_move, bold)
        sheet.merge_range('A10:C10', 'Partner', text_1)
        # sheet.write('F10', 'NotDue', text_1)
        # num_ranges = self.period_limit // self.period_length
        custom_periods = [30, 30, 30, 30, 60, 185, 365]

        num_ranges = len(custom_periods)

        start_row = 7
        start_col = 4
        col = 5
        row = 11
        data_col = 6
        data_row = 11
        # col = 2
        # for i in range(num_ranges, -1, -1):
        sheet.merge_range('D10:D11', 'Sales person', text_1)
        sheet.merge_range('E10:E11', 'Category', text_1)
        for i in range(0, num_ranges + 1, 1):
            sheet.write(start_row + 2, col, data['data']['form'][str(i)]['name'], text_1)
            col += 1
        sheet.write(start_row + 2, col, 'Unallocated Payment', text_1)
        col += 1
        sheet.write(start_row + 2, col, 'Customer Prepayment', text_1)
        col += 1
        sheet.write(start_row + 2, col, 'Total', text_1)
        if data['res']:
            sheet.merge_range('A11:C11', 'Account Total In OMR', text_1)
            sheet.write(start_row + 3, start_col, data['total'][-1], text_1)
            start_col += 1
            for i in range(1, num_ranges + 2, 1):
                sheet.write(start_row + 3, start_col, data['total'][i], text_1)
                start_col += 1

            sheet.write(start_row + 3, start_col, data['total_open_amount'], text_1)
            start_col += 1
            sheet.write(start_row + 3, start_col, data['total_prepayment_amount'], text_1)
            total = data['total'][0] + data['total_open_amount'] - data['total_prepayment_amount']
            sheet.write(start_row + 3, start_col + 1, total, text_1)
            for rec in data["res"]:
                data_col = 5
                sheet.merge_range('A' + str(row + 1) + ':C' + str(row + 1), rec['name'], left_align)
                sheet.write('D' + str(row + 1), rec['sales'], left_align)
                sheet.write('E' + str(row + 1), rec['categ'], left_align)
                for i in range(0, num_ranges + 1, 1):
                    sheet.write(row, data_col, rec[str(i)], text)
                    data_col += 1
                sheet.write('N' + str(row + 1), rec['open_amount'], text)
                sheet.write('O' + str(row + 1), rec['open_prepay_amount'], text)
                line_total = rec['total'] + rec['open_amount'] - rec['open_prepay_amount']
                sheet.write('P' + str(row + 1), line_total, text)
                # sheet.write('F' + str(row + 1), rec['direction'], text)

                row += 1
                data_row += 1

    def print__xlsx(self):
        """print xlsx"""
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},

        }
        # docids = {
        #
        #     'form': self.read()[0],
        #     'ids': active_ids_tmp,
        #     'context': {'active_model': active_model},
        #
        # }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_report_xl(workbook, a=data, )

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Aged Partner Balance'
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
