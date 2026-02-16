from odoo import models, fields, api
from odoo.exceptions import ValidationError
import io
import json
from odoo.tools import date_utils
from odoo.tools.misc import xlsxwriter
import datetime


class ReportWizard(models.TransientModel):
    _name = 'report.wizard'
    _description = 'Report Wizard'

    from_date = fields.Date(string='From Date', default=fields.Date.today())
    to_date = fields.Date(string='To Date', default=fields.Date.today())
    book_ids = fields.Many2many('books.details', string='Choose Products')
    customer = fields.Boolean(string='Customer')
    product = fields.Boolean(string='Product')
    partner_id = fields.Many2one('res.partner', string=" Choose Customers")
    product_reservation_id = fields.Many2one('product.reservation', string='Product Reservation')

    @api.onchange('customer', 'product')
    def _onchange_customer_product(self):
        self.partner_id = False
        self.book_ids = False

    def print_report(self):
        vals = {}
        reservation_list = []
        # if self.product and self.customer:
        if self.customer:
            customer_list = self.env['product.reservation'].search([
                ('customer_id.id', '=', self.partner_id.id
                 ), ('reserved_date', '>=', self.from_date), ('reserved_date', '<=', self.to_date)
            ])

            for list in customer_list:
                for rec in list.order_line_ids.product_id.related_book_id:
                    vals = {
                        'sequence_number': list.sequence_number,
                        'name': rec.name,
                        'reserved_date': list.reserved_date,
                        'state': dict(list._fields['state'].selection).get(list.state),
                    }
                    reservation_list.append(vals)
            print('customer_listlllllllllllll', reservation_list)
            print('customer_list', customer_list)

        elif self.product:
            for book in self.book_ids:
                customer_list = self.env['product.reservation'].search([
                    ('order_line_ids.product_id.related_book_id', '=', book.ids),
                    ('reserved_date', '>=', self.from_date),
                    ('reserved_date', '<=', self.to_date),

                ])

                for list in customer_list:
                    for rec in list.order_line_ids.product_id.related_book_id:
                        vals = {
                            'sequence_number': list.sequence_number,
                            'name': rec.name,
                            'related_partner_id': list.customer_id.name,
                            'reserved_date': list.reserved_date,
                            'state': dict(list._fields['state'].selection).get(list.state),
                        }
                        reservation_list.append(vals)
                print('customer_listlllllllllllll', reservation_list)
                print('customer_list', customer_list)
        else:
            raise ValidationError("Choose product or customer")

        data = {'from_date': self.from_date, 'to_date': self.to_date, 'book_ids': self.book_ids.ids,
                'partner_id': self.partner_id.name, 'customer_list': reservation_list,
                'reservation_list': reservation_list, 'customer': self.customer, 'product': self.product}
        return self.env.ref('book_details.action_report_pdf').report_action(self, data=data)

    def print_xlsx_report(self):
        if self.from_date > self.to_date:
            raise ValidationError('Start Date must be less than End Date')
        vals = {}
        reservation_list = []
        if self.customer:
            customer_list = self.env['product.reservation'].search([
                ('customer_id.id', '=', self.partner_id.id
                 ), ('reserved_date', '>=', self.from_date), ('reserved_date', '<=', self.to_date)
            ])

            for list in customer_list:
                for rec in list.order_line_ids.product_id.related_book_id:
                    vals = {
                        'sequence_number': list.sequence_number,
                        'name': rec.name,
                        'reserved_date': list.reserved_date,
                        'state': dict(list._fields['state'].selection).get(list.state),
                    }
                    reservation_list.append(vals)
            print('customer_listlllllllllllll', reservation_list)
            print('customer_list', customer_list)

        elif self.product:
            for book in self.book_ids:
                customer_list = self.env['product.reservation'].search([
                    ('order_line_ids.product_id.related_book_id', '=', book.ids),
                    ('reserved_date', '>=', self.from_date),
                    ('reserved_date', '<=', self.to_date),

                ])

                for list in customer_list:
                    for rec in list.order_line_ids.product_id.related_book_id:
                        vals = {
                            'sequence_number': list.sequence_number,
                            'name': rec.name,
                            'related_partner_id': list.customer_id.name,
                            'reserved_date': list.reserved_date,
                            'state': dict(list._fields['state'].selection).get(list.state),
                        }
                        reservation_list.append(vals)
                print('customer_listlllllllllllll', reservation_list)
                print('customer_list', customer_list)
        else:
            raise ValidationError("Choose product or customer")
        data = {
            'from_date': self.from_date,
            'to_date': self.to_date, 'book_ids': self.book_ids.ids,
            'partner_id': self.partner_id.name, 'customer_list': reservation_list,
            'reservation_list': reservation_list, 'customer': self.customer, 'product': self.product
        }
        return {
            'type': 'ir.actions.report',
            'data': {'model': 'report.wizard',
                     'options': json.dumps(data,
                                           default=date_utils.json_default),
                     'output_format': 'xlsx',
                     'report_name': 'Book reservation Report',
                     },
            'report_type': 'xlsx',
        }

    def get_xlsx_report(self, data, response):
        from_date = data['from_date']
        to_date = data['to_date']
        partner_id = data['partner_id']
        customer = data['customer']
        product = data['product']
        customer_list = data['customer_list']

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()
        cell_format = workbook.add_format(
            {'font_size': '12px', 'align': 'center'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px'})
        txt = workbook.add_format({'font_size': '10px', 'align': 'center'})

        header_row_style = workbook.add_format({'bold': True, 'align': 'center', 'border': True})
        from_date_formate = datetime.datetime.strptime(from_date, '%Y-%m-%d').strftime('%d-%m-%Y')
        to_date_formate = datetime.datetime.strptime(to_date, '%Y-%m-%d').strftime('%d-%m-%Y')

        sheet.merge_range('B2:I3', 'Reserved List', head)

        sheet.merge_range('A8:B8', 'From Date:', cell_format)
        sheet.merge_range('C8:D8', from_date_formate)
        sheet.write('F8', 'To Date:', cell_format)
        sheet.merge_range('G8:H8', to_date_formate)

        if customer:
            sheet.merge_range('D5:G6', partner_id, head)
            print('customer_list bgdfgdg', customer_list)
            row = 9
            col = 0
            sl_no = 1
            sheet.write(row, col, 'Sl.No', header_row_style)
            sheet.merge_range(row, col + 1, row, col + 3, 'Sequence Number', header_row_style)
            sheet.merge_range(row, col + 4, row, col + 5, 'Book Name', header_row_style)
            sheet.merge_range(row, col + 6, row, col + 7, 'Reservation Date', header_row_style)
            sheet.write(row, col + 8, 'State', header_row_style)
            row += 2
            for book in customer_list:
                reserved_date_format = datetime.datetime.strptime(book['reserved_date'], '%Y-%m-%d').strftime(
                    '%d-%m-%Y')
                sheet.write(row, col, sl_no, txt)
                sheet.merge_range(row, col + 1, row, col + 3, book['sequence_number'], txt)
                sheet.merge_range(row, col + 4, row, col + 5, book['name'], txt)
                sheet.merge_range(row, col + 6, row, col + 7, reserved_date_format, txt)
                sheet.write(row, col + 8, book['state'], txt)
                row += 1
                sl_no = sl_no + 1
        elif product:
            row = 9
            col = 0
            sl_no = 1
            sheet.write(row, col, 'Sl.No', header_row_style)
            sheet.merge_range(row, col + 1, row, col + 3, 'Sequence Number', header_row_style)
            sheet.merge_range(row, col + 4, row, col + 5, 'Book Name', header_row_style)
            sheet.merge_range(row, col + 6, row, col + 7, 'Reservation Date', header_row_style)
            sheet.merge_range(row, col + 8, row, col + 9, 'Customer Name', header_row_style)
            sheet.write(row, col + 10, 'State', header_row_style)
            row += 2
            for book in customer_list:
                reserved_date_format = datetime.datetime.strptime(book['reserved_date'], '%Y-%m-%d').strftime(
                    '%d-%m-%Y')
                sheet.write(row, col, sl_no, txt)
                sheet.merge_range(row, col + 1, row, col + 3, book['sequence_number'], txt)
                sheet.merge_range(row, col + 4, row, col + 5, book['name'], txt)
                sheet.merge_range(row, col + 6, row, col + 7, reserved_date_format, txt)
                sheet.merge_range(row, col + 8, row, col + 9, book['related_partner_id'], txt)
                sheet.write(row, col + 10, book['state'], txt)
                row += 1
                sl_no = sl_no + 1

        workbook.close()
        output.seek(0)
        response.stream.write(output.read())
        output.close()
