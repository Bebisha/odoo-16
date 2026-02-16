import calendar
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from xlsxwriter import workbook

from odoo import models, fields, api

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class SRMEReport(models.TransientModel):
    _name = 'srme.report'
    _description = "SRME Report"

    @api.model
    def year_selection(self):
        year = 2020
        year_list = []
        while year != 3000:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))
    current_month = fields.Selection([
        ('1', 'January'),
        ('2', 'February'),
        ('3', 'March'),
        ('4', 'April'),
        ('5', 'May'),
        ('6', 'June'),
        ('7', 'July'),
        ('8', 'August'),
        ('9', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December')], string='Month', required=True, default=str(datetime.now().month))

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('SMRE Report')
        heading = workbook.add_format(
            {'border': 2, 'valign': 'vcenter', 'bold': True, 'font_size': 10, 'align': 'center'})
        right_data_border = workbook.add_format(
            {'border': 2, 'left': True, 'bottom': True, 'top': True, 'font_size': 10, 'align': 'center'})
        right_bottom_border = workbook.add_format(
            {'bold': True, 'border': 2, 'left': True, 'top': True, 'font_size': 10, 'align': 'center'})
        left_data_border = workbook.add_format(
            {'border': 2, 'right': True, 'bottom': True, 'top': True, 'font_size': 10, 'align': 'left'})
        left_head_data_border = workbook.add_format(
            {'border': 2, 'right': True, 'bottom': True, 'top': True, 'font_size': 10, 'align': 'center'})
        left_bottom_border = workbook.add_format(
            {'bold': True, 'border': 2, 'right': True, 'top': True, 'font_size': 10, 'align': 'center'})
        bottom_total_border = workbook.add_format(
            {'bold': True, 'border': 2, 'right': True, 'left': True, 'top': True, 'font_size': 10,
             'align': 'center'})
        align = workbook.add_format({'border': 1, 'font_size': 10, 'align': 'center'})

        year = int(self.year)
        product_product = self.env['product.product'].search(
            ['|', ('company_id', '=', False), ('company_id.dunlop', '=', True)])
        origin = product_product.read_group([], fields=['origin_id'], groupby=['origin_id'])
        months = []
        for month in range(1, 12 + 1):
            month_abbr = calendar.month_abbr[month]
            months.append((month, month_abbr, year))

        sheet.set_column(0, 0, 44)
        sheet.set_column(1, 1, 15)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 15)
        sheet.set_column(4, 4, 15)
        sheet.set_column(6, 6, 44)

        sheet.merge_range('A3:E4', "REPORT FOR THE MONTH OF %s.%s" % (calendar.month_abbr[int(self.current_month)]
                                                                      .upper(), self.year), heading)
        row = 4
        col = 0
        for org in origin:
            if org.get('origin_id'):
                country_id = org.get('origin_id')[0]
                origin_id = self.env['res.country'].browse(country_id)

                sheet.merge_range(row, col, row, col + 4, origin_id.name.upper(), heading)
                sheet.write(row + 1, col + 0, 'SIZE', heading)
                sheet.write(row + 1, col + 1, 'Opening Stock', heading)
                sheet.write(row + 1, col + 2, 'Receipt', heading)
                sheet.write(row + 1, col + 3, 'Sale', heading)
                sheet.write(row + 1, col + 4, 'Closing Stock', heading)
                quant_obj = self.env.get('stock.move.line')
                total_open = total_sale = total_receipt = total_closing = 0
                closing_stock = 0
                product_category = product_product.read_group([('origin_id', '=', origin_id.id)], fields=['categ_id'],
                                                              groupby=['categ_id'])
                for cat in product_category:
                    if cat.get('categ_id'):
                        categ_id = cat.get('categ_id')[0]
                        category = self.env['product.category'].browse(categ_id)
                        open_qty = receipt_qty = sale_qty = 0
                        for product in product_product.search(
                                [('categ_id', '=', category.id), ('origin_id', '=', origin_id.id)]):
                            beginning_stock = quant_obj.search([('product_id', '=', product.id)])
                            for stock in beginning_stock:
                                if (stock['date'].month < int(self.current_month)) and (
                                        stock['date'].year <= int(self.year)):
                                    if stock.state == 'done':
                                        if stock.picking_type_id:
                                            if stock.picking_id.state == 'done':
                                                if stock.picking_type_id.code == 'incoming':
                                                    open_qty += stock.qty_done

                                                elif stock.picking_type_id.code == 'outgoing':
                                                    open_qty -= stock.qty_done

                                        else:
                                            open_qty += stock.qty_done

                                elif (stock['date'].month == int(self.current_month)) and (
                                        stock['date'].year == int(self.year)):
                                    if stock.state == 'done':
                                        if stock.picking_type_id.code == 'incoming':
                                            receipt_qty += stock.qty_done
                                        if stock.picking_type_id.code == 'outgoing':
                                            sale_qty += stock.qty_done

                            closing_stock = open_qty + receipt_qty - sale_qty
                            sheet.write(row + 2, col + 0, category.name, left_data_border)
                            sheet.write(row + 2, col + 1, open_qty, align)
                            sheet.write(row + 2, col + 2, receipt_qty, align)
                            sheet.write(row + 2, col + 3, sale_qty, align)
                            sheet.write(row + 2, col + 4, closing_stock, right_data_border)
                        total_open += open_qty
                        total_receipt += receipt_qty
                        total_sale = +sale_qty
                        total_closing += closing_stock
                        row += 1
                sheet.write(row + 2, col + 0, 'TOTAL', left_bottom_border)
                sheet.write(row + 2, col + 1, total_open, bottom_total_border)
                sheet.write(row + 2, col + 2, total_receipt, bottom_total_border)
                sheet.write(row + 2, col + 3, total_sale, bottom_total_border)
                sheet.write(row + 2, col + 4, total_closing, right_bottom_border)
                row += 6

        # ----Monthly Wise ----
        row = 2
        col = 6
        sheet.set_row(2, 25)
        sheet.merge_range('G3:T3', "JAN - DEC. %s SALES" % self.year, heading)
        sheet.write('G4', 'Category', left_head_data_border)
        sheet.write('H4', 'Jan', align)
        sheet.write('I4', 'Feb', align)
        sheet.write('J4', 'Mar', align)
        sheet.write('K4', 'Apr', align)
        sheet.write('L4', 'May', align)
        sheet.write('M4', 'Jun', align)
        sheet.write('N4', 'Jul', align)
        sheet.write('O4', 'Aug', align)
        sheet.write('P4', 'Sept', align)
        sheet.write('Q4', 'Oct', align)
        sheet.write('R4', 'Nov', align)
        sheet.write('S4', 'Dec', align)
        sheet.write('T4', 'Total', right_data_border)
        month_list = {}
        list_monthly_sale_data = []
        # for org in origin:
        #     if org.get('origin_id'):
        #         country_id = org.get('origin_id')[0]
        #         origin_id = self.env['res.country'].browse(country_id)
        product_category = product_product.read_group([], fields=['categ_id'],
                                                      groupby=['categ_id'])
        for cat in product_category:
            if cat.get('categ_id'):
                categ_id = cat.get('categ_id')[0]
                category = self.env['product.category'].browse(categ_id)
                origin_sale_data = {
                    'category': category.name,
                    'months': {},
                    'total': 0,
                }
                total = 0
                for month in months:
                    sale_delivery = 0

                    month_list.update({
                        list(month)[0]:
                            {
                                'sale_delivery': sale_delivery
                            }
                    })
                    for product in product_product.search([('categ_id', '=', category.id)]):

                        sale_order = self.env['sale.order.line'].search(
                            [('product_id', '=', product.id)])

                        for sale in sale_order:
                            if sale['order_id']['state'] in ['sale', 'done']:
                                if (sale['order_id']['date_order'].month == list(month)[0]) and (
                                        sale['order_id']['date_order'].year == list(month)[2]):
                                    sale_delivery += sale.qty_delivered
                                    total += sale.qty_delivered
                                    month_list.update({
                                        list(month)[0]:
                                            {
                                                'sale_delivery': sale_delivery
                                            }
                                    })
                        if sale_order:
                            origin_sale_data['months'].update(month_list)
                            origin_sale_data['total'] = total

                if origin_sale_data['months']:
                    list_monthly_sale_data.append(origin_sale_data)

        for data in list_monthly_sale_data:
            sheet.write(row + 2, col + 0, data['category'], left_data_border)
            if data['months']:
                for i in data['months']:
                    sheet.write(row + 2, col + 1, data['months'][i]['sale_delivery'], align)
                    col += 1
                sheet.write(row + 2, col + 1, data['total'], right_data_border)
                row += 1

            col = 6
        sheet.write(row + 2, col + 0, 'TOTAL', left_bottom_border)

        monthly_total = 0

        for mon in months:
            month_total = 0
            for data in list_monthly_sale_data:
                for i in data['months']:
                    if list(mon)[0] == i:
                        month_total += data['months'][i]['sale_delivery']
                        monthly_total += data['months'][i]['sale_delivery']
            sheet.write(row + 2, col + 1, month_total, bottom_total_border)
            col += 1
        sheet.write(row + 2, col + 1, monthly_total, right_bottom_border)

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
        report_name = 'SRME Report'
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
