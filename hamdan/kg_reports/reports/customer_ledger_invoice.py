from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from xlsxwriter import workbook

from odoo import models, fields

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class CustomerLedgerInvoice(models.TransientModel):
    _name = 'customer.ledger.invoice'
    _description = "Customer Ledger with Invoice"

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)
    partner_ids = fields.Many2many('res.partner', string="Customer")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Customer Ledger With Invoice Report')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        format_price = workbook.add_format(
            {"num_format": "0.0", 'border': 1, 'font_size': 10})
        format_line_amt = workbook.add_format(
            {"num_format": "0.00", 'border': 1, 'font_size': 10})
        format_total = workbook.add_format(
            {"num_format": "0.000", 'border': 1, 'font_size': 10})
        sum_format = workbook.add_format({'border': 1, 'bold': True, 'font_size': 12, 'italic': True})
        neg_align = workbook.add_format({'border': 1, 'font_size': 10, 'font_color': 'red'})
        #
        sheet.set_column(0, 0, 10)
        sheet.set_column(1, 1, 20)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 12)
        sheet.set_column(4, 4, 40)
        sheet.set_column(5, 5, 30)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 50)
        sheet.set_column(8, 8, 10)
        sheet.set_column(9, 9, 10)
        sheet.set_column(10, 10, 20)
        sheet.set_column(11, 11, 10)
        sheet.set_column(12, 12, 12)
        sheet.set_column(13, 13, 12)
        sheet.set_column(14, 14, 13)
        sheet.set_column(15, 15, 10)
        sheet.set_column(16, 16, 10)
        sheet.set_column(17, 17, 13)
        sheet.set_column(18, 18, 13)
        sheet.set_column(19, 19, 20)
        sheet.set_column(20, 20, 20)

        sheet.write('A1', 'Branch', heading)
        sheet.write('B1', 'Doc Type', heading)
        sheet.write('C1', 'Doc No', heading)
        sheet.write('D1', 'Date Ordered', heading)
        sheet.write('E1', 'Customer Name', heading)
        sheet.write('F1', 'Customer Group', heading)
        sheet.write('G1', 'Order Ref', heading)
        sheet.write('H1', 'Product Name', heading)
        sheet.write('I1', 'Origin', heading)
        sheet.write('J1', 'Brand', heading)
        sheet.write('K1', 'Category', heading)
        sheet.write('L1', 'Qty Entered', heading)
        sheet.write('M1', 'Qty Delivered', heading)
        sheet.write('N1', 'Qty Invoiced', heading)
        sheet.write('O1', 'Actual Price', heading)
        sheet.write('P1', 'List Price', heading)
        sheet.write('Q1', 'Line Amt', heading)
        sheet.write('R1', 'Date Invoiced', heading)
        sheet.write('S1', 'Sales Rep', heading)
        sheet.write('T1', 'Shipment/Receipt', heading)
        sheet.write('U1', 'Inv  Description', heading)
        row = 0
        col = 0
        total = 0

        if self.partner_ids:
            for partner in self.partner_ids:
                invoice_id = self.env['account.move'].search(
                    [('partner_id', '=', partner.id), ('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
                     ('company_id', '=', self.company_id.id), ('date', '>=', self.date_from),
                     ('date', '<=', self.date_to)])
                for invoice in invoice_id:
                    for line in invoice.invoice_line_ids:
                        branch = invoice.branch_id.name
                        doc_type = dict(invoice.fields_get(allfields=['move_type'])['move_type']['selection'])[
                            invoice.move_type]
                        doc_no = invoice.name
                        date = invoice.date.strftime('%d/%m/%Y')
                        customer_name = invoice.partner_id.name
                        customer_group = invoice.partner_id.business_group_id.name
                        ref = line.sale_line_ids.order_id.name
                        product_name = line.product_id.name
                        origin = line.product_id.origin_id.name
                        brand = line.product_id.brand_id.name
                        category = line.product_id.categ_id.name
                        qty_entered = line.sale_line_ids.product_uom_qty
                        qty_delivered = line.sale_line_ids.qty_delivered
                        qty_invoiced = line.sale_line_ids.qty_invoiced
                        actual_price = line.sale_line_ids.price_unit
                        list_price = line.product_id.list_price
                        line_amount = line.price_subtotal
                        date_invoiced = invoice.invoice_date.strftime('%d/%m/%Y')
                        sale_rep = invoice.invoice_user_id.name
                        picking_ids = line.sale_line_ids.move_ids.picking_id
                        shipment = False
                        for picking in picking_ids:
                            shipment = picking.name if not shipment else "%s, %s" %(shipment, picking.name)
                        inv_description = invoice.name
                        if branch:
                            sheet.write(row + 1, col, branch, align)
                        else:
                            sheet.write(row + 1, col, '', align)
                        if doc_type:
                            sheet.write(row + 1, col + 1, doc_type, align)
                        else:
                            sheet.write(row + 1, col + 1, '', align)
                        if doc_no:
                            sheet.write(row + 1, col + 2, doc_no, align)
                        else:
                            sheet.write(row + 1, col + 2, '', align)
                        if date:
                            sheet.write(row + 1, col + 3, date, align)
                        else:
                            sheet.write(row + 1, col + 3, '', align)
                        if customer_name:
                            sheet.write(row + 1, col + 4, customer_name, align)
                        else:
                            sheet.write(row + 1, col + 4, '', align)
                        if customer_group:
                            sheet.write(row + 1, col + 5, customer_group, align)
                        else:
                            sheet.write(row + 1, col + 5, '', align)
                        if ref:
                            sheet.write(row + 1, col + 6, ref, align)
                        else:
                            sheet.write(row + 1, col + 6, '', align)
                        if product_name:
                            sheet.write(row + 1, col + 7, product_name, align)
                        else:
                            sheet.write(row + 1, col + 7, '', align)
                        if origin:
                            sheet.write(row + 1, col + 8, origin, align)
                        else:
                            sheet.write(row + 1, col + 8, '', align)
                        if brand:
                            sheet.write(row + 1, col + 9, brand, align)
                        else:
                            sheet.write(row + 1, col + 9, '', align)
                        if category:
                            sheet.write(row + 1, col + 10, category, align)
                        else:
                            sheet.write(row + 1, col + 10, '', align)
                        sheet.write(row + 1, col + 11, qty_entered, align)
                        sheet.write(row + 1, col + 12, qty_delivered, align)
                        sheet.write(row + 1, col + 13, qty_invoiced, align)
                        sheet.write(row + 1, col + 14, actual_price, format_price)
                        sheet.write(row + 1, col + 15, list_price, format_price)
                        sheet.write(row + 1, col + 16, line_amount, format_line_amt)
                        total += line_amount
                        sheet.write(row + 1, col + 17, date_invoiced, align)
                        sheet.write(row + 1, col + 18, sale_rep, align)
                        if shipment:
                            sheet.write(row + 1, col + 19, shipment, align)
                        else:
                            sheet.write(row + 1, col + 19, '', align)
                        sheet.write(row + 1, col + 20, inv_description, align)
                        row += 1
                sheet.write(row + 1, col, 'Sum', sum_format)
                sheet.write(row + 1, col + 1, '', sum_format)
                sheet.write(row + 1, col + 2, '', sum_format)
                sheet.write(row + 1, col + 3, '', sum_format)
                sheet.write(row + 1, col + 4, '', sum_format)
                sheet.write(row + 1, col + 5, '', sum_format)
                sheet.write(row + 1, col + 6, '', sum_format)
                sheet.write(row + 1, col + 7, '', sum_format)
                sheet.write(row + 1, col + 8, '', sum_format)
                sheet.write(row + 1, col + 9, '', sum_format)
                sheet.write(row + 1, col + 10, '', sum_format)
                sheet.write(row + 1, col + 11, '', sum_format)
                sheet.write(row + 1, col + 12, '', sum_format)
                sheet.write(row + 1, col + 13, '', sum_format)
                sheet.write(row + 1, col + 14, '', sum_format)
                sheet.write(row + 1, col + 15, '', sum_format)
                sheet.write(row + 1, col + 16, total, format_total)
                sheet.write(row + 1, col + 17, '', sum_format)
                sheet.write(row + 1, col + 18, '', sum_format)
                sheet.write(row + 1, col + 19, '', sum_format)
                sheet.write(row + 1, col + 20, '', sum_format)
        else:
            partner_id = self.env['res.partner'].search([])
            for partner in partner_id:

                invoice_id = self.env['account.move'].search(
                    [('partner_id', '=', partner.id), ('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
                     ('company_id', '=', self.company_id.id), ('date', '>=', self.date_from),
                     ('date', '<=', self.date_to)])

                for invoice in invoice_id:
                    for line in invoice.invoice_line_ids:
                        branch = invoice.branch_id.name
                        doc_type = dict(invoice.fields_get(allfields=['move_type'])['move_type']['selection'])[
                            invoice.move_type]
                        doc_no = invoice.name
                        date = invoice.date.strftime('%d/%m/%Y')
                        customer_name = invoice.partner_id.name
                        customer_group = invoice.partner_id.business_group_id.name
                        ref = line.sale_line_ids.order_id.name
                        product_name = line.product_id.name
                        origin = line.product_id.origin_id.name
                        brand = line.product_id.brand_id.name
                        category = line.product_id.categ_id.name
                        qty_entered = line.sale_line_ids.product_uom_qty
                        qty_delivered = line.sale_line_ids.qty_delivered
                        qty_invoiced = line.sale_line_ids.qty_invoiced
                        actual_price = line.sale_line_ids.price_unit
                        list_price = line.product_id.list_price
                        line_amount = line.price_subtotal
                        date_invoiced = invoice.invoice_date.strftime('%d/%m/%Y')
                        sale_rep = invoice.invoice_user_id.name
                        picking_ids = line.sale_line_ids.move_ids.picking_id
                        shipment = False
                        for picking in picking_ids:
                            shipment = picking.name if not shipment else "%s, %s" %(shipment, picking.name)

                        # shipment = line.sale_line_ids.move_ids.picking_id.name
                        inv_description = invoice.name
                        if branch:
                            sheet.write(row + 1, col, branch, align)
                        else:
                            sheet.write(row + 1, col, '', align)

                        if doc_type:
                            sheet.write(row + 1, col + 1, doc_type, align)
                        else:
                            sheet.write(row + 1, col + 1, '', align)

                        if doc_no:
                            sheet.write(row + 1, col + 2, doc_no, align)
                        else:
                            sheet.write(row + 1, col + 2, '', align)

                        if date:
                            sheet.write(row + 1, col + 3, date, align)
                        else:
                            sheet.write(row + 1, col + 3, '', align)

                        if customer_name:
                            sheet.write(row + 1, col + 4, customer_name, align)
                        else:
                            sheet.write(row + 1, col + 4, '', align)
                        #
                        if customer_group:
                            sheet.write(row + 1, col + 5, customer_group, align)
                        else:
                            sheet.write(row + 1, col + 5, '', align)

                        if ref:
                            sheet.write(row + 1, col + 6, ref, align)
                        else:
                            sheet.write(row + 1, col + 6, '', align)

                        if product_name:
                            sheet.write(row + 1, col + 7, product_name, align)
                        else:
                            sheet.write(row + 1, col + 7, '', align)

                        if origin:
                            sheet.write(row + 1, col + 8, origin, align)
                        else:
                            sheet.write(row + 1, col + 8, '', align)

                        if brand:
                            sheet.write(row + 1, col + 9, brand, align)
                        else:
                            sheet.write(row + 1, col + 9, '', align)

                        if category:
                            sheet.write(row + 1, col + 10, category, align)
                        else:
                            sheet.write(row + 1, col + 10, '', align)
                        sheet.write(row + 1, col + 11, qty_entered, align)
                        sheet.write(row + 1, col + 12, qty_delivered, align)
                        sheet.write(row + 1, col + 13, qty_invoiced, align)
                        sheet.write(row + 1, col + 14, actual_price, format_price)
                        sheet.write(row + 1, col + 15, list_price, format_price)
                        sheet.write(row + 1, col + 16, line_amount, format_line_amt)
                        total += line_amount
                        sheet.write(row + 1, col + 17, date_invoiced, align)
                        sheet.write(row + 1, col + 18, sale_rep, align)
                        if shipment:
                            sheet.write(row + 1, col + 19, shipment, align)
                        else:
                            sheet.write(row + 1, col + 19, '', align)
                        sheet.write(row + 1, col + 20, inv_description, align)
                        row += 1
                sheet.write(row + 1, col, 'Sum', sum_format)
                sheet.write(row + 1, col + 1, '', sum_format)
                sheet.write(row + 1, col + 2, '', sum_format)
                sheet.write(row + 1, col + 3, '', sum_format)
                sheet.write(row + 1, col + 4, '', sum_format)
                sheet.write(row + 1, col + 5, '', sum_format)
                sheet.write(row + 1, col + 6, '', sum_format)
                sheet.write(row + 1, col + 7, '', sum_format)
                sheet.write(row + 1, col + 8, '', sum_format)
                sheet.write(row + 1, col + 9, '', sum_format)
                sheet.write(row + 1, col + 10, '', sum_format)
                sheet.write(row + 1, col + 11, '', sum_format)
                sheet.write(row + 1, col + 12, '', sum_format)
                sheet.write(row + 1, col + 13, '', sum_format)
                sheet.write(row + 1, col + 14, '', sum_format)
                sheet.write(row + 1, col + 15, '', sum_format)
                sheet.write(row + 1, col + 16, total, format_total)
                sheet.write(row + 1, col + 17, '', sum_format)
                sheet.write(row + 1, col + 18, '', sum_format)
                sheet.write(row + 1, col + 19, '', sum_format)
                sheet.write(row + 1, col + 20, '', sum_format)

    def print_ledger_xlsx(self):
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
        report_name = 'Customer Ledger with Invoice report'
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
