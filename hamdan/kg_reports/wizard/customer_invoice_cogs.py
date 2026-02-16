# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from datetime import datetime
from odoo import models, fields, api
from io import BytesIO
import xlsxwriter

try:
    from base64 import encodebytes
except ImportError:
    from base64 import encodestring as encodebytes


class CustomerInvoiceCogsWizard(models.TransientModel):
    """Outstanding Statement wizard."""

    _name = "customer.invoice.cogs.wizard"
    _description = "Customer Ledger with Invoice COGS"

    partner_ids = fields.Many2many('res.partner', string='Customer')
    date_start = fields.Date()
    date_end = fields.Date(required=True, default=fields.Date.context_today)
    is_as_on_date = fields.Boolean("As on Date", default=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        readonly=True,
    )
    xlsx_file = fields.Binary('File', readonly=True)
    xlsx_filename = fields.Char('Filename', readonly=True)

    @api.onchange('is_as_on_date')
    def onchange_start_date(self):
        if self.is_as_on_date:
            self.date_start = False

    def print_xlsx(self):
        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)
        data = {
            'form': self.read()[0],
        }
        self.generate_xlsx_report(workbook, data=data)
        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Customer Ledger with Invoice COGS'
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'xlsx_file': fout, 'xlsx_filename': filename})
        file_io.close()
        filename += '%2Exlsx'
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=xlsx_file&download=true&filename=' + filename,
        }

    def generate_xlsx_report(self, workbook, data=None):
        domain = [('move_type', 'in', ('out_invoice', 'out_refund')), ('state', '=', 'posted'), ('company_id', '=', self.company_id.id)]
        if self.partner_ids:
            domain.append(('partner_id', 'in', self.partner_ids.ids))
        if self.date_start:
            domain.append(('invoice_date', '>=', self.date_start))
        if self.date_end:
            domain.append(('invoice_date', '<=', self.date_end))

        moves = self.env['account.move'].search(domain)

        products = moves.mapped('invoice_line_ids').mapped('product_id')
        sheet = workbook.add_worksheet("Customer Ledger with Invoice COGS")
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'border': 1, })
        txt_right = workbook.add_format({'num_format': '#,##0.000', 'align': 'right', 'font_size': '10px', 'border': 1, })
        txt_left = workbook.add_format({'align': 'left', 'font_size': '10px', 'border': 1, })
        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'border': 1, 'bold': True,
             'text_wrap': True})
        sheet.set_column(0, 7, 20)
        sheet.set_column(8, 8, 30)
        sheet.set_column(9, 9, 20)
        sheet.set_column(10, 11, 10)
        sheet.set_column(12, 16, 20)
        sheet.set_column(17, 17, 10)
        sheet.set_column(18, 25, 20)
        sheet.write(0, 0, 'Branch', heading)
        sheet.write(0, 1, 'Doc Type', heading)
        sheet.write(0, 2, 'Document No', heading)
        sheet.write(0, 3, 'Date Ordered', heading)
        sheet.write(0, 4, 'Business Partner', heading)
        sheet.write(0, 5, 'Customer Group', heading)
        sheet.write(0, 6, 'Order Reference', heading)
        sheet.write(0, 7, 'Cust PO Date', heading)
        sheet.write(0, 8, 'Product', heading)
        sheet.write(0, 9, 'Lot No', heading)
        sheet.write(0, 10, 'Product Category', heading)
        sheet.write(0, 11, 'Quantity', heading)
        sheet.write(0, 12, 'Qty Invoiced', heading)
        sheet.write(0, 13, 'Unit Price', heading)
        sheet.write(0, 14, 'Unit COGS', heading)
        sheet.write(0, 15, 'Line Amt', heading)
        sheet.write(0, 16, 'Payment', heading)
        sheet.write(0, 17, 'Payment Date', heading)
        sheet.write(0, 18, 'Payment Amount', heading)
        sheet.write(0, 19, 'Total COGS', heading)
        sheet.write(0, 20, 'GP', heading)
        sheet.write(0, 21, 'GP%', heading)
        sheet.write(0, 22, 'Date Invoiced', heading)
        sheet.write(0, 23, 'Sales Rep', heading)
        sheet.write(0, 24, 'Description', heading)
        sheet.write(0, 25, 'Origin', heading)
        sheet.write(0, 26, 'Brand', heading)

        row = 1
        col = 0
        for prod in list(set(products)):
            inv_lines = moves.mapped('invoice_line_ids').filtered(lambda x: x.product_id.id == prod.id)
            for move in inv_lines:
                sale_line_cost = move.sudo().sale_line_ids[0].purchase_price if move.sudo().sale_line_ids else move.product_id.standard_price
                margin = move.price_subtotal - (move.quantity * sale_line_cost)
                if move.move_id.move_type == 'out_refund':
                    margin = -abs(margin)
                margin_per = (margin / move.price_subtotal) * 100 if move.price_subtotal else 0
                if move.move_id.move_type == 'out_refund':
                    margin_per = -abs(margin_per)
                so = self.env['sale.order'].search([('name', '=', move.move_id.invoice_origin)], limit=1)
                sheet.write(row, col, move.move_id.branch_id.name if move.move_id.branch_id else '', txt_left)
                sheet.write(row, col + 1, '', txt_left)
                sheet.write(row, col + 2, move.move_id.name if move.move_id.name else '', txt_left)
                sheet.write(row, col + 3, str(so.date_order) if so.date_order else move.date, txt)
                sheet.write(row, col + 4, move.move_id.partner_id.name if move.move_id.partner_id else '', txt_left)
                sheet.write(row, col + 5,
                            move.move_id.partner_id.business_group_id.name if move.move_id.partner_id.business_group_id else '',
                            txt_left)
                sheet.write(row, col + 6, so.name if so.name else '', txt_left)
                sheet.write(row, col + 7, str(so.lpo_date) if so.lpo_date else '', txt_left)
                sheet.write(row, col + 8, move.sudo().product_id.name if move.sudo().product_id else '', txt_left)
                lot_name = ''
                sale_line = move.sudo().sale_line_ids[0] if move.sudo().sale_line_ids else None

                if sale_line:
                    move_id = sale_line.move_ids[0] if sale_line.move_ids else None

                    if move_id:
                        move_line = move_id.move_line_ids[0] if move_id.move_line_ids else None

                        if move_line and move_line.lot_id:
                            lot_name = move_line.lot_id.name

                sheet.write(row, col + 9, lot_name, txt_left)
                sheet.write(row, col + 10,
                            move.sudo().product_id.categ_id.name if move.sudo().product_id.categ_id else '', txt_left)
                sheet.write(row, col + 11,
                            sum(move.sale_line_ids.mapped('product_uom_qty')) if move.sale_line_ids else 0, txt)
                move_qty = move.quantity if move.quantity else 0
                if move.move_id.move_type == 'out_refund':
                    move_qty = -abs(move_qty)
                sheet.write(row, col + 12, move_qty, txt)
                sheet.write(row, col + 13, move.price_unit if move.price_unit else 0, txt_right)
                line_amount = move.price_subtotal if move.price_subtotal else 0
                if move.move_id.move_type == 'out_refund':
                    line_amount = -abs(line_amount)
                cost = so.order_line.filtered(lambda x:x.product_id == prod)
                prod_cost = 0
                if cost:
                    if len(cost) > 1:
                        prod_cost = sum(cost.mapped('purchase_price'))/len(cost)
                    else:
                        prod_cost = cost.purchase_price
                sheet.write(row, col + 14, prod_cost,txt_right)
                sheet.write(row, col + 15, line_amount, txt_right)
                sheet.write(row, col + 16, '', txt_left)
                sheet.write(row, col + 17, '', txt_left)
                sheet.write(row, col + 18, '', txt_left)
                sheet.write(row, col + 19, sale_line_cost, txt_right)
                sheet.write(row, col + 20, margin, txt_right)
                sheet.write(row, col + 21, margin_per, txt_right)
                sheet.write(row, col + 22, str(move.move_id.invoice_date) if move.move_id.invoice_date else '', txt)
                # sheet.write(row, col + 21, so.user_id.name if so.user_id else '', txt_left)
                sheet.write(row, col + 23, move.move_id.invoice_user_id.name if move.move_id.invoice_user_id else '', txt_left)
                sheet.write(row, col + 24, move.name if move.name else '', txt_left)
                sheet.write(row, col + 25, move.move_id.invoice_origin if move.move_id.invoice_origin else '', txt_left)

                sheet.write(row, col + 26,
                            move.sudo().product_id.brand_id.name if move.sudo().product_id.brand_id else '', txt_left)
                row += 1

        workbook.close()
