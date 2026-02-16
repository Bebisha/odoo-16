from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from itertools import groupby
from odoo import models, fields, api, _
from dateutil.relativedelta import relativedelta

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class ReportCogs(models.Model):
    _name = 'cogs.report.wizard'

    start_date = fields.Date(string='From Date')
    end_date = fields.Date(string="To Date", default=lambda self: fields.datetime.today())
    product_ids = fields.Many2many('product.template', domain=[('detailed_type', '=', 'product')])
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def action_print_cogs_pdf_report(self):
        values, header_lot = self.get_report_values()
        data = {
            'form': self.read()[0],
            'values': values,
            'header_lot': header_lot

        }
        return self.env.ref('kg_reports.template_product_cogs_pdf_report').report_action(None, data=data)

    def get_report_values(self):
        product_data = []
        header_lot = []
        current_year = datetime.now().year
        starting_year = 2019
        years = [str(year) for year in range(starting_year, current_year + 1)]
        quant_obj = self.env['stock.quant'].sudo()

        product_ids = self.product_ids if self.product_ids else quant_obj.search([
            ('quantity', '>', 0),
            ('location_id.usage', '=', 'internal'),
            ('company_id', '=', self.company_id.id),
        ]).mapped('product_tmpl_id')

        for product in product_ids:
            total_qty = product.qty_available
            quantity_on_hand = quant_obj.search([
                ('product_tmpl_id', '=', product.id),
                ('quantity', '>', 0),
                ('location_id.usage', '=', 'internal'),
                ('company_id', '=', self.company_id.id)
            ])
            total_qty = sum(quantity_on_hand.mapped('inventory_quantity_auto_apply'))
            product_lot = quantity_on_hand.mapped('lot_id')
            vals = {}

            for lot in product_lot:
                lot_name = lot.lot_year
                if lot_name in years:
                    if lot_name not in header_lot:
                        header_lot.append(lot_name)
                    quantity = sum(quantity_on_hand.filtered(lambda q: q.lot_id == lot).mapped('quantity'))
                    vals[lot_name] = quantity

            product_sales = self.env['sale.order.line'].search([
                ('product_template_id', '=', product.id),
                ('order_id.state', '=', 'sale'),
                ('order_id.date_order', '>=', self.start_date),
                ('order_id.date_order', '<=', self.end_date)
            ])

            # product_sales = self.env['account.move.line'].sudo().search(
            #     [('product_id', '=', product.product_variant_id.id),
            #      ('move_id.move_type', 'in', ['out_invoice', 'out_refund']),
            #      ('move_id.invoice_date', '>=', self.start_date),
            #      ('move_id.invoice_date', '<=', self.end_date), ('move_id.state', '=', 'posted'),
            #      ('company_id', '=', self.company_id.id)])

            sum_product_qty = sum(product_sales.mapped('qty_delivered'))
            unit_cogs = product.standard_price

            values = {
                'code': product.default_code,
                'size': product.name,
                'category': product.categ_id.name,
                'origin_id': product.origin_id.name,
                'unit_cogs': unit_cogs,
                'total_avl_qty': total_qty,
                'lots': vals,
                'sold_qty': sum_product_qty,
                'cogs': total_qty * unit_cogs
            }
            product_data.append(values)

        if header_lot:
            header_lot = sorted(header_lot, reverse=True)

        return product_data, header_lot

    def action_print_cogs_xlsx_print(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        values, header_lot = self.get_report_values()
        data = {
            'form': self.read()[0],
            'ids': active_ids_tmp,
            'values': values,
            'header_lot': header_lot,
            'context': {'active_model': active_model}}

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Product COGS Report'
        filename = '%s_%s.xlsx' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }

    def generate_xlsx_report(self, workbook, data, objs=None):
        sheet = workbook.add_worksheet("Product On-Hand COGS Report")
        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        center_align = workbook.add_format({
            'font_size': 10,
            'align': 'vcenter',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        right_align = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        right_align_cogs = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': '#FFFFFF',
            'num_format': '0.000'
        })
        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 2,
            'bold': True,
            'bg_color': '#97C0D8'
        })
        head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 20,
            'valign': 'vcenter',
            'font_color': '#000000',
            'bg_color': '#FFFFFF'
        })
        company_head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 10,
            'valign': 'vcenter',
            'font_color': '#000000',
            'bg_color': '#FFFFFF'
        })
        bold = workbook.add_format({'bold': True})
        sheet.set_column(0, 0, 2)
        sheet.set_column(1, 1, 15)
        sheet.set_column(2, 2, 40)
        sheet.set_column(3, 3, 25)
        sheet.set_column(4, 4, 15)
        sheet.set_column(6, 6, 15)
        sheet.set_column(6, 6, 15)
        sheet.set_column(8, 8, 15)
        sheet.set_row(2, 20)
        row = 9
        col = 1

        sheet.merge_range('A1:L3', 'HAMDAN TRADING GROUP LLC: Dunlop', company_head)
        sheet.merge_range('A4:L6', 'Product On-Hand COGS Report', head)
        sheet.merge_range('A7:L7', 'Sale During the Period: %s -%s' % (
            self.start_date.strftime('%d/%m/%Y'), self.end_date.strftime('%d/%m/%Y')), bold)

        datas = data['values']
        header_lot = data['header_lot']
        if datas:
            # for line in datas:
            sheet.write(row, col, 'Internal Reference', heading)
            col += 1
            sheet.write(row, col, 'Product', heading)
            col += 1
            sheet.write(row, col, 'Category', heading)
            col += 1
            sheet.write(row, col, 'Origin', heading)
            col += 1
            sheet.write(row, col, 'Unit COGS', heading)
            col += 1
            sheet.write(row, col, 'Total Available QTY', heading)
            col += 1
            for dot_column in header_lot:
                sheet.write(row, col, dot_column + ' Dot', heading)
                col += 1
            sheet.write(row, col, 'COGS', heading)
            col += 1
            sheet.write(row, col, 'Sales QTY', heading)
            row += 1
            for item in datas:
                item_col = 1
                sheet.write(row, item_col, item['code'], left_align)
                item_col += 1
                sheet.write(row, item_col, item['size'], left_align)
                item_col += 1
                sheet.write(row, item_col, item['category'], left_align)
                item_col += 1
                sheet.write(row, item_col, item['origin_id'] if item['origin_id'] else '', left_align)
                item_col += 1
                sheet.write(row, item_col, item['unit_cogs'], center_align)
                item_col += 1
                sheet.write(row, item_col, item['total_avl_qty'], center_align)

                item_col += 1
                for dot_item in header_lot:
                    sheet.write(row, item_col, item['lots'].get(dot_item), center_align)
                    item_col += 1
                sheet.write(row, item_col, item['cogs'], center_align)
                item_col += 1
                sheet.write(row, item_col, item['sold_qty'], center_align)
                row += 1
