from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class PaymentDetails(models.TransientModel):
    _name = 'payment.details'
    _description = "Payment Details"

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)
    partner_ids = fields.Many2many('res.partner', string="Customer/Vendor")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    state = fields.Selection([
        ('outbound', 'Payment'),
        ('inbound', 'Receipt'),
    ], default='inbound', string='Payment Type', )

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if (self.date_from and self.date_to) and (self.date_from > self.date_to):
            raise ValidationError("Choose a valid period")

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Payment Details')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10, 'valign': 'vcenter'})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        format_amount = workbook.add_format(
            {"num_format": "0.000", 'border': 1, 'font_size': 10})
        # format_price = workbook.add_format(
        #     {"num_format": "0.0", 'border': 1, 'font_size': 10})
        # format_line_amt = workbook.add_format(
        #     {"num_format": "0.00", 'border': 1, 'font_size': 10})

        sum_format = workbook.add_format({'border': 1, 'bold': True, 'font_size': 10, 'italic': True})
        neg_align = workbook.add_format({"num_format": "0.000", 'border': 1, 'font_size': 10, 'font_color': 'red'})
        # #
        sheet.set_row(0, 25)
        sheet.set_column(0, 0, 28)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 45)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 13)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 13)
        sheet.set_column(8, 8, 13)
        sheet.set_column(9, 9, 20)
        sheet.set_column(10, 10, 15)
        sheet.set_column(11, 11, 10)
        sheet.set_column(12, 12, 15)
        sheet.set_column(13, 13, 20)

        sheet.write('A1', 'Bank Account', heading)
        sheet.write('B1', 'Trx Date', heading)
        sheet.write('C1', 'Document No', heading)
        sheet.write('D1', 'Business Partner ', heading)
        sheet.write('E1', 'Allocated', heading)
        sheet.write('F1', 'Unallocated Amt', heading)
        # sheet.write('G1', 'Charge', heading)
        sheet.write('G1', 'Available Amt', heading)
        sheet.write('H1', 'Cheque No', heading)
        # sheet.write('I1', 'Over/Under Payment', heading)
        sheet.write('I1', 'Payment Amt', heading)
        sheet.write('J1', 'Reconciled', heading)
        sheet.write('K1', 'Tender type', heading)
        sheet.write('L1', 'Sales Rep', heading)
        domain = [('date', '>=', self.date_from), ('date', '<=', self.date_to), ('is_internal_transfer', '=', False),
        ('company_id', '=', self.company_id.id), ('state', '=', 'posted')]
        if self.state:
            domain.append(('payment_type', '=', self.state))
        if self.partner_ids:
            domain.append(('partner_id', 'in', self.partner_ids.ids))
        payments = self.env['account.payment'].search(domain)
        row = 1
        col = 0
        total = 0
        for payment in payments:
            bank = payment.partner_bank_id.bank_id.name
            date = payment.date
            if date:
                date = date.strftime("%d/%m/%Y")
            doc_name = payment.name
            partner_id = payment.partner_id.name
            tender_type = payment.payment_method_line_id

            # allocated = payment.
            cheque_id = self.env['pdc.wizard'].search([('payment_id', '=', payment.id)])
            cheque_name = payment.cheque_leaf_no.name if payment.cheque_leaf_no.name else ''
            if payment.partner_type == 'customer':
                payment_amt = payment.amount
            else:
                payment_amt = abs(payment.amount)

            allocated_amt = payment.amount if payment.reconciled_invoices_count != 0 else ''
            unallocated_amt = '' if payment.reconciled_invoices_count != 0 else payment.amount
            reconcile = payment.is_reconciled
            sheet.write(row, col, bank or '', align)
            sheet.write(row, col + 1, date or '', align)
            sheet.write(row, col + 2, doc_name or '', align)
            sheet.write(row, col + 3, partner_id or '', align)
            sheet.write(row, col + 4, allocated_amt, align)  # need to allocated
            sheet.write(row, col + 5, unallocated_amt, align)  # need to allocated amt
            # sheet.write(row, col + 6, '', align)  # need to charge
            line_allocated_amt = float(allocated_amt or 0.0)
            available_amount = payment_amt - line_allocated_amt
            sheet.write(row, col + 6, available_amount, align)  # need to available amt
            sheet.write(row, col + 7, cheque_name or '', align)  # need to cheque no
            # sheet.write(row, col + 8, 'aaaaaa', align)  # Over/Under Payment
            if payment.partner_type == 'customer':
                sheet.write(row, col + 8, payment_amt, format_amount)
            else:
                sheet.write(row, col + 8, -payment_amt, neg_align)

            total += payment_amt
            if reconcile == 1:
                sheet.write(row, col + 9, "Yes", align)
            else:
                sheet.write(row, col + 9, "No", align)
            sheet.write(row, col + 10, tender_type.name, align)
            sheet.write(row, col + 11, payment.partner_id.user_id.name or '', align)

            row += 1
        sheet.write(row, col, 'Sum', sum_format)
        sheet.write(row, col + 1, '', sum_format)
        sheet.write(row, col + 2, '', sum_format)
        sheet.write(row, col + 3, '', sum_format)
        sheet.write(row, col + 4, '', sum_format)
        sheet.write(row, col + 5, '', sum_format)
        # sheet.write(row, col + 6, '', sum_format)
        sheet.write(row, col + 6, '', sum_format)
        sheet.write(row, col + 7, '', sum_format)
        # sheet.write(row, col + 8, '', sum_format)
        sheet.write(row, col + 8, total, sum_format)
        sheet.write(row, col + 9, '', sum_format)
        sheet.write(row, col + 10, '', sum_format)
        sheet.write(row, col + 11, '', sum_format)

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
        report_name = 'Payment Details'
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
