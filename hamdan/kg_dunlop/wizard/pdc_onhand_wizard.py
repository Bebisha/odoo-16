# -*- coding: utf-8 -*-
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

import xlsxwriter

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class PdcOnHand(models.TransientModel):
    _name = "pdc.onhand.wizard"

    date_from = fields.Date(string="Date From", default=fields.Date.context_today)
    date_to = fields.Date(string="Date To", required=True, default=fields.Date.context_today)
    partner_ids = fields.Many2many('res.partner', string='Partner')
    is_as_on_date = fields.Boolean("Reporting as on Date", default=True)

    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValidationError('Choose valid period')

    @api.onchange('is_as_on_date')
    def onchange_start_date(self):
        if self.is_as_on_date:
            self.date_from = False

    def get_report_values(self):
        pdc_vals = []
        partners = self.partner_ids

        if not partners:
            partners = self.env['res.partner'].search([])
        for partner in partners:
            # pdc_id = self.env['pdc.wizard'].search(
            #     [('partner_id', '=', partner.id), ('cheque_date', '>=', self.date_from),
            #      ('cheque_date', '<=', self.date_to), ('company_id', '=', self.company_id.id),
            #      ('type', '=', 'pdc')]).ids
            domain = [('partner_id', '=', partner.id),
                      ('cheque_date', '<=', self.date_to), ('company_id', '=', self.company_id.id),
                      ('type', '=', 'pdc')]

            if not self.is_as_on_date:
                domain += ('cheque_date', '>=', self.date_from),
            pdc_id = self.env['pdc.wizard'].search(domain).ids

            for vals in pdc_id:

                value = self.env['pdc.wizard'].browse(vals)
                state = dict(value.fields_get(allfields=['state'])['state']['selection'])[
                    value.state]

                doc_no = value.name
                doc_date = value.payment_date
                cheque_no = value.reference
                pdc_date = value.cheque_date
                partner = value.partner_id.name
                description = ''
                count = 0
                amount = value.payment_amount
                for rec in value.kg_invoice_ids:
                    count += 1
                    if count == 1:
                        description += rec.name
                    elif count > 1:
                        description += ',' + rec.name

                pdc = {
                    'doc_no': doc_no,
                    'doc_date': doc_date,
                    'cheque_no': cheque_no,
                    'pdc_date': pdc_date,
                    'partner_id': partner,
                    'description': description,
                    'amount': float(amount),
                    'state': state,


                }
                if pdc:
                    pdc_vals.append(pdc)
        return pdc_vals

    def print_pdc_pdf(self):
        lines = self.get_report_values()
        company = self.company_id.id
        data = {
            'form': self.read()[0],
            'pdc_vals': lines,
            'currency': self.env['res.company'].browse(company).currency_id.name,
            'is_as_on_date': self.is_as_on_date
        }

        return self.env.ref('kg_dunlop.action_print_pdc_onhand').report_action(self, data=data)

    def genarate_xlsx(self, workbook, data=None, objs=None):

        lines = self.get_report_values()
        company = self.company_id
        data = {
            'form': self.read()[0],
            'pdc_vals': lines,
            'currency': self.env['res.company'].browse(company.id).currency_id.name
        }
        sheet = workbook.add_worksheet('General Ledger Report')

        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px', })
        sub_head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '15px', })
        text_1 = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '10px'})
        bold = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '10px', 'border': 1})
        text = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'border': 1})

        to_date_str = str(self.date_to)
        to_date = datetime.strptime(to_date_str, "%Y-%m-%d").strftime("%d-%b-%Y")
        if lines:
            if self.date_from:
                from_date_str = str(self.date_from)
                from_date = datetime.strptime(from_date_str, "%Y-%m-%d").strftime("%d-%b-%Y")

                sheet.merge_range('F8:J8', "From " + ': ' + from_date + ' - ' + ' To ' + ': ' + to_date, text_1)
            else:
                sheet.merge_range('F8:J8', "Date " + ': ' + to_date, text_1)

            sheet.merge_range('G2:I3', 'HTG-' + company.name, head)
            sheet.merge_range('F5:J6', "Customer PDC's On hand Report", sub_head)

            sheet.write('A10', 'S/N', bold)
            sheet.merge_range('B10:C10', 'Doc No', bold)
            sheet.merge_range('D10:E10', 'Doc Date', bold)
            sheet.write('F10', 'Chq No', bold)
            sheet.merge_range('G10:H10', 'PDC Date', bold)
            sheet.merge_range('I10:L10', 'Customer Name', bold)
            sheet.merge_range('M10:N10', 'Description', bold)
            sheet.write('O10', 'Amount', bold)
            sheet.write('P10', 'State', bold)
            sheet.merge_range('O9:P9', 'currency : ' + data['currency'], text_1)
            row = 10
            no = 1

            for rec in data['pdc_vals']:
                doc_date_str = str(rec['doc_date'])
                doc_date = datetime.strptime(doc_date_str, "%Y-%m-%d").strftime("%d-%b-%Y")
                pdc_date_str = str(rec['pdc_date'])
                pdc_date = datetime.strptime(pdc_date_str, "%Y-%m-%d").strftime("%d-%b-%Y")
                sheet.write('A' + str(row + 1), no, text)
                sheet.merge_range('B' + str(row + 1) + ':C' + str(row + 1), rec['doc_no'] or '', text)
                sheet.merge_range('D' + str(row + 1) + ':E' + str(row + 1), doc_date or '', text)
                sheet.write('F' + str(row + 1), rec['cheque_no'] or '', text)
                sheet.merge_range('G' + str(row + 1) + ':H' + str(row + 1), pdc_date or '', text)
                sheet.merge_range('I' + str(row + 1) + ':L' + str(row + 1), rec['partner_id'] or '', text)
                sheet.merge_range('M' + str(row + 1) + ':N' + str(row + 1), rec['description'] or '', text)
                sheet.write('O' + str(row + 1), rec['amount'], text)
                sheet.write('P' + str(row + 1), rec['state'], text)
                row += 1
                no += 1
        else:
            raise ValidationError('There is no record available')

    def print_pdc_xlsx(self):
        """print xlsx"""
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.genarate_xlsx(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'PDC on hand Report'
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
