from base64 import encodebytes
from datetime import datetime
from io import BytesIO


from odoo import models, fields, api
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class InvoiceDetailsXlsxReport(models.TransientModel):
    _name = "invoice.details"
    _description = "Invoice Details"

    date_from = fields.Date("Start Date")
    date_to = fields.Date("End Date")
    invoice_type = fields.Selection([('customer', 'Customer'), ('supplier', 'Vendor'), ('both', 'Both')], default="both", required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    partner_ids = fields.Many2many('res.partner', string="Customer / Vendor")

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if (self.date_from and self.date_to) and (self.date_from > self.date_to):
            raise ValidationError("Choose a valid period")

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Customer Details')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        format_total = workbook.add_format(
            {"num_format": "0.000", 'border': 1, 'font_size': 10})
        sum_format = workbook.add_format({'border': 1, 'bold': True, 'font_size': 10, 'italic': True})
        sheet.set_column(0, 0, 7)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 45)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 18)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 10)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 45)

        sheet.write('A1', 'Currency', heading)
        sheet.write('B1', 'Collection Status', heading)
        sheet.write('C1', 'Doc Type', heading)
        sheet.write('D1', 'Business Partner ', heading)
        sheet.write('E1', 'Document No', heading)
        sheet.write('F1', 'Date Invoiced', heading)
        sheet.write('G1', 'Order Reference', heading)
        sheet.write('H1', 'Grand Total', heading)
        sheet.write('I1', 'Sales Rep', heading)
        sheet.write('J1', 'Description', heading)
        invoice_grand_total = 0.00

        domain = [('state', '=', 'posted'), ('company_id', '=', self.company_id.id)]
        if self.date_from:
            domain.append(('invoice_date', '>', self.date_from))
        if self.date_to:
            domain.append(('invoice_date', '<=', self.date_to))
        if self.partner_ids:
            domain.append(('partner_id', 'in', self.partner_ids.ids))
        if self.invoice_type == 'customer':
            domain.append(('move_type', '=', 'out_invoice'))
        elif self.invoice_type == 'supplier':
            domain.append(('move_type', '=', 'in_invoice'))
        else:
            domain.append(('move_type', 'in', ['out_invoice', 'in_invoice']))

        moves = self.env['account.move'].search(domain, order="invoice_date asc")
        row = 0
        col = 0
        for inv in moves:
            currency_id = inv.currency_id.name
            move_type = dict(inv.fields_get(allfields=['move_type'])['move_type']['selection'])[inv.move_type]
            partner_name = inv.partner_id.name
            doc_no = inv.name
            date_invoice = ''
            if inv.invoice_date:
                date_invoice = inv.invoice_date.strftime("%d/%m/%Y")
            if len(inv.line_ids.sale_line_ids) > 1:
                order_ref = inv.line_ids.sale_line_ids[0].order_id.name
            else:
                order_ref = inv.line_ids.sale_line_ids.order_id.name
            price_total = inv.amount_total
            invoice_grand_total += price_total
            sale_rep = inv.invoice_user_id.name
            payment_state = dict(inv.fields_get(allfields=['payment_state'])['payment_state']['selection'])[inv.payment_state]
            payment_reference = inv.payment_reference
            sheet.write(row + 1, col, currency_id if currency_id else '', align)
            sheet.write(row + 1, col + 1, payment_state if payment_state else '', align)  # need to add collection status
            sheet.write(row + 1, col + 2, move_type if move_type else '', align)
            sheet.write(row + 1, col + 3, partner_name if partner_name else '', align)
            sheet.write(row + 1, col + 4, doc_no if doc_no else '', align)
            sheet.write(row + 1, col + 5, date_invoice if date_invoice else '', align)
            sheet.write(row + 1, col + 6, order_ref if order_ref else '', align)
            sheet.write(row + 1, col + 7, price_total if price_total else 0.000, format_total)
            sheet.write(row + 1, col + 8, sale_rep if sale_rep else '', align)
            sheet.write(row + 1, col + 9, payment_reference if payment_reference else '', align)  # need to add description
            row += 1
        sheet.write(row + 1, col, "Sum", sum_format)
        sheet.write(row + 1, col + 1, "", align)
        sheet.write(row + 1, col + 2, "", align)
        sheet.write(row + 1, col + 3, "", align)
        sheet.write(row + 1, col + 4, "", align)
        sheet.write(row + 1, col + 5, "", align)
        sheet.write(row + 1, col + 6, "", align)
        sheet.write(row + 1, col + 7, invoice_grand_total if invoice_grand_total else 0.00, format_total)
        sheet.write(row + 1, col + 8, "", align)
        sheet.write(row + 1, col + 9, "", align)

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
        report_name = 'Invoice Details'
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
