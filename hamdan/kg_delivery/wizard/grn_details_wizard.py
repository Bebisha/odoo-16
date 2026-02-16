from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class GRNDetailsWizard(models.Model):
    _name = "kg.grn.details.wizard"
    _description = "GRN Details"

    date_from = fields.Datetime("Start Date")
    date_to = fields.Datetime("End Date")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('GRN Details')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        sum_format = workbook.add_format({'border': 1, 'bold': True, 'font_size': 10, 'italic': True})
        sheet.set_column(0, 0, 10)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 10)
        sheet.set_column(3, 3, 45)
        sheet.set_column(4, 4, 13)
        sheet.set_column(5, 5, 15)
        sheet.set_column(6, 6, 15)
        sheet.set_column(7, 7, 18)
        sheet.set_column(8, 8, 20)
        sheet.set_column(9, 9, 45)
        sheet.set_column(10, 10, 10)
        sheet.set_column(11, 11, 10)
        sheet.set_column(14, 12, 20)
        sheet.set_column(15, 13, 20)
        sheet.set_column(16, 14, 45)

        sheet.write('A1', 'Acct Date', heading)
        sheet.write('B1', 'Created Date', heading)
        sheet.write('C1', 'Date Received', heading)
        sheet.write('D1', 'Business Partner ', heading)
        sheet.write('E1', 'Purchase No', heading)
        sheet.write('F1', 'Purchase Date', heading)
        sheet.write('G1', 'Document No', heading)
        sheet.write('H1', 'Movement Date', heading)
        sheet.write('I1', 'Order Reference', heading)
        sheet.write('J1', 'Product', heading)
        sheet.write('K1', 'PO Quantity', heading)
        sheet.write('L1', 'Quantity', heading)
        sheet.write('M1', 'Cost', heading)
        sheet.write('N1', 'Currency', heading)
        sheet.write('O1', 'Warehouse', heading)
        sheet.write('P1', 'Classification', heading)
        sheet.write('Q1', 'Product Category', heading)


        move_id = self.env['stock.move'].search(
            [('picking_type_id.code', '=', 'incoming'), ('date', '>=', self.date_from),
             ('date', '<=', self.date_to), ('picking_id.state', '=', 'done')])
        qty_sum = sum(move_id.mapped('product_uom_qty'))
        if move_id:
            row = 0
            col = 0
            po_qty_sum = 0

            for vals in move_id:
                acc_date = datetime.strftime(vals.date, "%d/%m/%Y")
                created_date = datetime.strftime(vals.picking_id.create_date, "%d/%m/%Y")
                date_received = datetime.strftime(vals.picking_id.scheduled_date, "%d/%m/%Y")
                if vals.picking_id.partner_id:
                    business_partner = vals.picking_id.partner_id.name
                else:
                    business_partner = ''
                purchase_number = ''
                purchase_date = ''
                currency = ''
                po_qty = 0
                if vals.purchase_line_id.order_id:
                    purchase_number = vals.purchase_line_id.order_id.name
                    purchase_date = datetime.strftime(vals.purchase_line_id.order_id.date_approve, "%d/%m/%Y")
                    po_qty = vals.purchase_line_id.product_qty
                    po_qty_sum += po_qty
                    currency = vals.purchase_line_id.order_id.currency_id.name
                document_number = vals.picking_id.name
                movement_date = datetime.strftime(vals.picking_id.date_done, "%d/%m/%Y")
                if vals.picking_id.origin:
                    order_ref = vals.picking_id.origin
                else:
                    order_ref = ''
                product = vals.product_id.name
                qty = vals.product_uom_qty
                if vals.warehouse_id.name:
                    warehouse = vals.warehouse_id.name
                else:
                    warehouse = ''
                classification = vals.company_id.country_id.name
                product_category = vals.product_id.categ_id.complete_name
                cost = vals.purchase_line_id.price_unit


                sheet.write(row + 1, col, acc_date, align)
                sheet.write(row + 1, col + 1, created_date, align)
                sheet.write(row + 1, col + 2, date_received, align)
                sheet.write(row + 1, col + 3, business_partner, align)
                sheet.write(row + 1, col + 4, purchase_number, align)
                sheet.write(row + 1, col + 5, purchase_date, align)
                sheet.write(row + 1, col + 6, document_number, align)
                sheet.write(row + 1, col + 7, movement_date, align)
                sheet.write(row + 1, col + 8, order_ref, align)
                sheet.write(row + 1, col + 9, product, align)
                sheet.write(row + 1, col + 10, po_qty, align)
                sheet.write(row + 1, col + 11, qty, align)
                sheet.write(row + 1, col + 12, cost, align)
                sheet.write(row + 1, col + 13, currency, align)
                sheet.write(row + 1, col + 14, warehouse, align)
                sheet.write(row + 1, col + 15, classification, align)
                sheet.write(row + 1, col + 16, product_category, align)

                row += 1
            sheet.write(row + 1, col + 9, 'Total Quantity', sum_format)
            sheet.write(row + 1, col + 10, po_qty_sum, sum_format)
            sheet.write(row + 1, col + 11, qty_sum, sum_format)

        if not move_id:
            raise ValidationError(_('No data in this date range'))

    def xlsx_print(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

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
        report_name = 'GRN Details'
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
