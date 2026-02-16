from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class TaxReport(models.TransientModel):
    _name = 'tax.report.wizard'

    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    # is_sale = fields.Boolean(default=True, string="Sale/Purchase")
    tax_type = fields.Selection([('sale', 'Sale'), ('purchase', 'Purchase')], default='sale', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.constrains('start_date', 'end_date')
    def _check_date(self):
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValidationError(_('End date cannot be greater than start date.'))

    def print_tax_report(self):
        start_date = self.start_date.strftime('%d.%m.%Y')
        end_date = self.end_date.strftime('%d.%m.%Y')
        data = {
            'form': self.read()[0],
            'start_date': start_date,
            'end_date': end_date,
            'company': self.company_id.name,
            'tax_details_lst': self.get_tax_details(),
        }

        return self.env.ref('accounting_pdf_reports.action_print_tax_report').report_action(self, data=data)

    def get_tax_details(self):
        tax_details_lst = []
        tax_ids = self.env['account.tax'].search([('type_tax_use', '=', self.tax_type)])
        journal_items = self.env['account.move.line'].sudo().search(
            [('tax_ids', '=', tax_ids.ids), ('company_id', '=', self.company_id.id),
             ('date', '>=', self.start_date),
             ('date', '<=', self.end_date), ('parent_state', '=', 'posted')])
        output_vat_acc_ids = self.env['account.account'].search([('code', '=', '22400004')]).ids
        input_vat_acc_ids = self.env['account.account'].search([('code', '=', '32700002')]).ids
        # for item in journal_items:
        #     invoices = item.move_id.invoice_line_ids.filtered(lambda x: x.display_type not in ('line_note', 'line_section'))
        for invoice in journal_items:
            vat_amount = invoice.price_total - invoice.price_subtotal
            invoice_amount = invoice.price_subtotal
            if invoice.account_id in self.env['account.account'].search([('code', 'in', ['22400004', '32700002'])]):
                vat_amount = invoice.price_subtotal
                invoice_amount = 0
            total_amount = invoice.price_total
            if invoice.move_id.move_type == 'out_refund':
                vat_amount = -abs(vat_amount)
                invoice_amount = -abs(invoice_amount)
                total_amount = -abs(total_amount)
            if invoice.move_id.move_type == 'in_refund':
                vat_amount = -abs(vat_amount)
                invoice_amount = -abs(invoice_amount)
                total_amount = -abs(total_amount)

            tax_details = {'date': invoice.date.strftime('%d.%m.%Y'),
                           'company_name': invoice.partner_id.name,
                           'tax_id': invoice.partner_id.vat,
                           'invoice_date': invoice.invoice_date,
                           'purpose': invoice.product_id.categ_id.name,
                           'vat': invoice.tax_ids.mapped('name')[0] if invoice.tax_ids and invoice.tax_ids.mapped(
                               'name') else '',
                           'invoice_amt': invoice_amount,
                           'vat_amt': vat_amount,
                           'total_amt': total_amount,
                           'tax_invoice': invoice.move_id.name,
                           'invoice_doc_no': invoice.move_id.name if self.tax_type == 'sale' else invoice.move_id.vendor_reference,
                           'gl_code': invoice.account_id.code,
                           'gol_name': invoice.account_id.name
                           }
            tax_details_lst.append(tax_details)
        if self.tax_type == 'sale':
            journal_items_non_group = self.env['account.move.line'].sudo().search(
                [('account_id', 'in', output_vat_acc_ids,), ('company_id', '=', self.company_id.id),
                 ('date', '>=', self.start_date), ('tax_ids', '=', False), ('tax_line_id', '=', False),
                 ('date', '<=', self.end_date), ('parent_state', '=', 'posted')])
            for rec in journal_items_non_group:
                tax_details_non_group = {'date': rec.date.strftime('%d.%m.%Y'),
                                         'company_name': rec.partner_id.name,
                                         'tax_id': rec.partner_id.vat,
                                         'invoice_date': rec.invoice_date,
                                         'purpose': rec.product_id.categ_id.name,
                                         'vat': rec.tax_ids.mapped('name') if rec.tax_ids and rec.tax_ids.mapped(
                                             'name') else '',
                                         'invoice_amt': rec.price_subtotal,
                                         'vat_amt': -abs(rec.balance),
                                         'total_amt': -abs(rec.balance),
                                         'tax_invoice': rec.move_id.name,
                                         'invoice_doc_no': rec.name,
                                         'gl_code': rec.account_id.code,
                                         'gol_name': rec.account_id.name
                                         }
                tax_details_lst.append(tax_details_non_group)
        else:
            journal_items_non_group = self.env['account.move.line'].sudo().search(
                [('account_id', 'in', input_vat_acc_ids), ('company_id', '=', self.company_id.id),
                 ('date', '>=', self.start_date), ('tax_ids', '=', False), ('tax_line_id', '=', False),
                 ('date', '<=', self.end_date), ('parent_state', '=', 'posted')])
            for rec in journal_items_non_group:
                tax_details_non_group = {'date': rec.date.strftime('%d.%m.%Y'),
                                         'company_name': rec.partner_id.name,
                                         'tax_id': rec.partner_id.vat,
                                         'invoice_date': rec.invoice_date,
                                         'purpose': rec.product_id.categ_id.name,
                                         'vat': rec.tax_ids.mapped('name') if rec.tax_ids and rec.tax_ids.mapped(
                                             'name') else '',
                                         'invoice_amt': rec.price_subtotal,
                                         'vat_amt': rec.balance,
                                         'total_amt': rec.balance,
                                         'tax_invoice': rec.move_id.name,
                                         'invoice_doc_no': rec.name,
                                         'gl_code': rec.account_id.code,
                                         'gol_name': rec.account_id.name
                                         }
                tax_details_lst.append(tax_details_non_group)
        return tax_details_lst

    def xlsx_print(self):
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
        report_name = 'Vat Check List'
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
        date_style = workbook.add_format({
            'align': 'center',
            'font_size': 12,
            'num_format': 'dd-MMM-yy',
            'bg_color': 'white',
            'bold': True,
            'valign': 'vcenter'
        })

        date = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'num_format': 'dd-mm-yy',
            'border': 1,
            'bg_color': 'white'
        })

        sheet = workbook.add_worksheet("Vat Checklist")

        align = workbook.add_format({
            'align': 'center',
            'font_size': 12,
            'bg_color': 'white',
            'bold': True,
            'valign': 'vcenter'
        })

        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': 'white'
        })

        right_align = workbook.add_format({
            'font_size': 10,
            'num_format': '0.000',
            'align': 'right',
            'border': 1,
            'bg_color': 'white'
        })

        cell_format = workbook.add_format({
            'font_size': 10,
            'bg_color': 'white',
            'border': 1
        })

        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bold': True,
            'bg_color': 'white'
        })

        head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 20,
            'valign': 'vcenter',
            'font_color': 'black',
            'bg_color': 'white'
        })

        plane = workbook.add_format({
            'bg_color': 'white'
        })

        txt = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'bg_color': 'white',
            'border': 1
        })
        sheet.set_column(0, 0, 5)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 40)
        sheet.set_column(3, 4, 15)
        sheet.set_column(6, 6, 15)
        sheet.set_column(7, 9, 15)
        sheet.set_column(10, 12, 15)
        sheet.set_column(13, 13, 30)
        sheet.set_row(1, 50)
        sheet.set_row(2, 20)
        sheet.set_row(4, 25)
        if self.tax_type == 'purchase':
            sheet.merge_range('A2:M2', 'Statement of Monthly VAT Input Register', head)
        else:
            sheet.merge_range('A2:M2', 'Statement of Monthly VAT OutPut Register', head)
        sheet.merge_range('A3:M3',
                          "For The Period of " + self.start_date.strftime('%d.%m.%Y') + " To" + self.end_date.strftime(
                              '%d.%m.%Y'), date_style)
        sheet.merge_range('A4:M4', self.company_id.name, align)
        sheet.write('A6', 'Sl No', heading)
        sheet.write('B6', 'Invoice Date', heading)
        sheet.write('C6', 'Company Name', heading)
        sheet.write('D6', 'Tax ID', heading)
        if self.tax_type == 'purchase':
            sheet.write('E6', 'Supplier Inv. Date', heading)
        else:
            sheet.write('E6', 'Purpose', heading)
        sheet.write('F6', 'VAT %', heading)
        sheet.write('G6', 'Invoice Amount', heading)
        sheet.write('H6', 'Vat Amount', heading)
        sheet.write('I6', 'Total Amount', heading)
        sheet.write('J6', 'Tax Invoice', heading)
        sheet.write('K6', 'Invoice Doc NO', heading)
        sheet.write('L6', 'GL Code', heading)
        sheet.write('M6', 'Gl-Name', heading)

        line = self.get_tax_details()
        if line:
            index = 1
            row = 5
            col = 0
            total_vat_amt = 0
            total_inv_amt = 0
            sum_of_total = 0

            for tax in line:
                sheet.write(row + 1, col, index, txt)
                sheet.write(row + 1, col + 1, tax['date'] if tax['date'] else '', left_align)
                sheet.write(row + 1, col + 2, tax['company_name'] if tax['company_name'] else '', cell_format)
                sheet.write(row + 1, col + 3, tax['tax_id'] if tax['tax_id'] else '', cell_format)
                if self.tax_type == 'purchase':
                    sheet.write(row + 1, col + 4, tax['invoice_date'] if tax['invoice_date'] else '', date)
                else:
                    sheet.write(row + 1, col + 4, tax['purpose'] if tax['purpose'] else '', cell_format)

                sheet.write(row + 1, col + 5, tax['vat'] if tax['vat'] else '', cell_format)
                sheet.write(row + 1, col + 6, tax['invoice_amt'] if tax['invoice_amt'] else '', right_align)
                sheet.write(row + 1, col + 7, tax['vat_amt'] if tax['vat_amt'] else '', right_align)
                sheet.write(row + 1, col + 8, tax['total_amt'] if tax['total_amt'] else '', right_align)
                sheet.write(row + 1, col + 9, tax['tax_invoice'] if tax['tax_invoice'] else '', cell_format)
                sheet.write(row + 1, col + 10, tax['invoice_doc_no'] if tax['invoice_doc_no'] else '', cell_format)
                sheet.write(row + 1, col + 11, tax['gl_code'] if tax['gl_code'] else '', cell_format)
                sheet.write(row + 1, col + 12, tax['gol_name'] if tax['gol_name'] else '', cell_format)
                total_vat_amt += tax['vat_amt']
                total_inv_amt += tax['invoice_amt']
                sum_of_total += tax['total_amt']

                row += 1
                index += 1
            sheet.merge_range(row + 1, 0, row + 1, 5, "TOTAL", heading)
            sheet.write(row + 1, col + 6, total_inv_amt, right_align)
            sheet.write(row + 1, col + 7, total_vat_amt, right_align)
            sheet.write(row + 1, col + 8, sum_of_total, right_align)
