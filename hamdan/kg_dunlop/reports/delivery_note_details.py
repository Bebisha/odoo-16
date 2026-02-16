from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class DeliveryNoteDetails(models.TransientModel):
    _name = "delivery.note.details"
    _description = "Delivery Note Details"

    date_from = fields.Date("Start Date", required=True)
    date_to = fields.Date("End Date", required=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string="Company")

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if (self.date_from and self.date_to) and (self.date_from > self.date_to):
            raise ValidationError("Choose a valid period")

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Customer Details')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        amt_total = workbook.add_format(
            {"num_format": "0.00", 'border': 1, 'font_size': 10})
        sum_format = workbook.add_format({'border': 1, 'bold': True, 'font_size': 10, 'italic': True})
        sheet.set_column(0, 0, 7)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 50)
        sheet.set_column(4, 4, 15)
        sheet.set_column(5, 5, 50)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 10)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 45)

        sheet.write('A1', 'Branch', heading)
        sheet.write('B1', 'Doc No', heading)
        sheet.write('C1', 'Date', heading)
        sheet.write('D1', 'Description', heading)
        sheet.write('E1', 'Customer', heading)
        sheet.write('F1', 'Product', heading)
        sheet.write('G1', 'Qty', heading)
        sheet.write('H1', 'Amt', heading)
        sheet.write('I1', 'Total', heading)
        sheet.write('J1', 'Sales Rep', heading)

        invoice = self.env['sale.order'].search(
            [('invoice_status', '=', 'to invoice'),
             ('delivery_status', 'in', ['full', 'partial']),
             ('date_order', '>=', self.date_from), ('date_order', '<=', self.date_to),
             ('state', '=', 'sale'),('company_id','=',self.company_id.id)])
        row = 0
        col = 0
        total_sum = 0
        qty_sum =0
        amt_sum = 0
        if invoice:

            for invoices in invoice:
                branch_id = invoices.branch_id
                date_order = datetime.strftime(invoices.date_order, "%d/%m/%Y")
                doc_no = invoices.name
                description = invoices.order_line.name
                customer = invoices.partner_id.name
                product = invoices.order_line.product_template_id.name
                quantity = invoices.order_line.qty_delivered - invoices.order_line.qty_invoiced
                amount = invoices.order_line.price_unit
                sales_rep = invoices.user_id.name

                total = quantity * amount
                qty_sum = sum(invoice.order_line.mapped('product_uom_qty'))
                amt_sum = sum(invoice.order_line.mapped('price_unit'))
                total_sum += total

                sheet.write(row + 1, col, branch_id.name or '', align)
                sheet.write(row + 1, col + 1, doc_no, align)

                sheet.write(row + 1, col + 2, date_order, align)
                sheet.write(row + 1, col + 3, description, align)
                sheet.write(row + 1, col + 4, customer, align)
                sheet.write(row + 1, col + 5, product, align)
                sheet.write(row + 1, col + 6, quantity, align)
                sheet.write(row + 1, col + 7, amount, amt_total)
                sheet.write(row + 1, col + 8, total, amt_total)
                sheet.write(row + 1, col + 9, sales_rep, align)
                row += 1

        sheet.write(row + 1, col, 'Sum', align)
        sheet.write(row + 1, col + 1, '', align)
        sheet.write(row + 1, col + 2, '', align)
        sheet.write(row + 1, col + 3, '', align)
        sheet.write(row + 1, col + 4, '', align)
        sheet.write(row + 1, col + 5, '', align)
        sheet.write(row + 1, col + 6, qty_sum, align)
        sheet.write(row + 1, col + 7, amt_sum, amt_total)
        sheet.write(row + 1, col + 8, total_sum, amt_total)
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
        report_name = 'Delivery Note Details'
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

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_to < rec.date_from:
                raise ValidationError(_('End Date must be greater than Start Date.'))

    def not_invoiced_delivery_note_pdf_report(self):
        domain = [('invoice_status', '=', 'to invoice'),
                  ('delivery_status', 'in', ['full', 'partial']), ('state', '=', 'sale')
                  ]
        if self.date_from:
            domain.append(('date_order', '>=', self.date_from))
        if self.date_to:
            domain.append(('date_order', '<=', self.date_to))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))
        invoices = self.env['sale.order'].search(domain)
        sale_list = []
        for invoice in invoices:
            sale_branch = ''
            for branch in invoice.picking_ids:
                if branch.branch_id:
                    sale_branch = branch.branch_id.name
                    break

            products_details = []
            if invoice.order_line:
                for prdct in invoice.order_line:
                    products_details.append({'product': prdct.product_template_id.name,
                                             'desc': prdct.name,
                                             'qty': prdct.product_uom_qty,
                                             'amt': prdct.price_subtotal
                                             })
            sale_data = {
                "branch": sale_branch,
                'doc_no': invoice.name,
                "date": invoice.date_order,
                'customer': invoice.partner_id.name,
                'products': products_details,
                'total': invoice.amount_total,
                'sales_rep': invoice.user_id.name
            }
            sale_list.append(sale_data)

        data = {
            'model_id': self.id,
            'to_date': self.date_to,
            'from_date': self.date_from,
            'sale_list': sale_list
        }
        return self.env.ref('kg_dunlop.action_not_invoiced_delivery_note_pdf_report').report_action(None, data=data)
