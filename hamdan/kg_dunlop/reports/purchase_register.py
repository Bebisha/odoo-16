from odoo import fields, models, _, api
from base64 import encodebytes
from datetime import datetime, time
from io import BytesIO
from datetime import datetime, time
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class PurchaseRegister(models.TransientModel):
    _name = 'purchase.register'

    partner_ids = fields.Many2many('res.partner', string='Vendor')
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    organisation_id = fields.Many2one('res.company', string='Organisation', required=True,
                                      default=lambda self: self.env.company)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def purchase_register_pdf_report(self):
        """ Retrieve data for generating a report."""
        from_date_str = self.from_date.strftime('%d-%b-%y')
        to_date_str = self.to_date.strftime('%d-%b-%y')
        from_date = self.from_date
        to_date = self.to_date
        organisation_id = self.organisation_id

        data = {
            'form': self.read()[0],
            'purchase_register': self.get_report_vals(),
        }
        data['form']['from_date'] = from_date_str
        data['form']['to_date'] = to_date_str
        return self.env.ref('kg_dunlop.action_print_purchase_register_report').report_action(None, data=data)

    def get_report_vals(self):
        from_date_start = datetime.combine(self.from_date, time.min)
        to_date_end = datetime.combine(self.to_date, time.max)
        domain = [('state', 'in', ['purchase', 'done']),
             ('date_order', '>=', from_date_start),
             ('date_order', '<=', to_date_end),
             ('company_id', '=', self.organisation_id.id)]
        if self.partner_ids:
            domain.append(('partner_id', 'in',  self.partner_ids.ids))
        vals = []
        purchase_ids = self.env['purchase.order'].search(domain)
        for purchase in purchase_ids:
            invoice_ids = purchase.invoice_ids.filtered(lambda x: x.state == 'posted')
            purchase_no = purchase.name
            # elif purchase_count > 1:
            #     purchase_no += ',' + purchase.name
            delivery = purchase.picking_ids
            count = 0
            description = ''
            landed_cost = 0

            for rec in delivery:
                landed = self.env['stock.landed.cost'].search([('picking_ids', '=', rec.id)])
                for cost in landed:
                    landed_cost += cost.amount_total
                count += 1
                if count == 1:
                    description += rec.name
                elif count > 1:
                    description += ',' + rec.name
            qty_received = 0
            total_product_qty = 0
            trans_currency_with_symbol = 0
            base_currency = 0

            for inv in invoice_ids:
                qty_received += sum(line.purchase_line_id.qty_received for line in inv.line_ids)
                total_product_qty += sum(line.purchase_line_id.product_qty for line in inv.line_ids)
                # trans_currency_with_symbol = f"{abs(i.amount_total_in_currency_signed)} {i.currency_id.symbol}"
                trans_currency_with_symbol += abs(inv.amount_total_in_currency_signed)
                base_currency += abs(inv.amount_total_signed)
            currency = purchase.currency_id.name

            purchase_register = {
                'purchase_no': purchase_no,
                'invoice_no': ', '.join(invoice_ids.mapped('name')),
                'invoice_date': ', '.join(str(date) for date in invoice_ids.mapped('invoice_date')),
                'vendor_name': purchase.partner_id.name,
                'total_product_qty': total_product_qty,
                'qty_received': qty_received,
                'base_currency': base_currency,
                'currency': currency,
                'trans_currency_with_symbol': trans_currency_with_symbol,
                'landed_cost': landed_cost,
                'transfers': description
            }
            vals.append(purchase_register)
        return vals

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
        report_name = 'Purchase Register Report'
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
        sheet = workbook.add_worksheet('Purchase Register')
        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        date_format = workbook.add_format(
            {'font_size': 10, 'align': 'center', 'num_format': 'dd-mm-yyyy', 'border': 1, 'bg_color': '#FFFFFF'})
        center_align = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'border': 1,
            'bg_color': '#FFFFFF'
        })
        right_align = workbook.add_format({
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
            'border': 1,
            'bold': True,
        })
        heading_no_border = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'top',
            'bold': True,
            'border': 0,
            'bg_color': '#FFFFFF'
        })
        heading_no_border_left = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'valign': 'top',
            'bold': True,
        })
        company_head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 15,
            'valign': 'vcenter',
            'font_color': '#000000',
            'bg_color': '#FFFFFF'
        })

        # Define formats

        sheet.merge_range(0, 0, 1, 12, "HAMDAN TRADING GROUP LLC :", company_head)
        sheet.merge_range(2, 0, 3, 12, self.organisation_id.name, company_head)
        sheet.merge_range(4, 0, 5, 1, "From Date :", heading_no_border)
        sheet.merge_range(4, 2, 5, 3, self.from_date.strftime('%d-%b-%y'), heading_no_border_left)
        sheet.merge_range(4, 4, 5, 4, "To Date :", heading_no_border)
        sheet.merge_range(4, 5, 5, 12, self.to_date.strftime('%d-%b-%y'), heading_no_border_left)
        # Add headers
        headers = [
            'Sl. No.', 'Purchase No.', 'Invoice No.', 'Invoice Date',
            'Vendor Name', 'Qty', 'Deliv. Qty', 'Transfers',
            'Currency', 'Inv. Amt in Trans. Curr.', 'Inv. Amt in Base Curr.',
            'Landed Cost', 'Net Cost in Base Curr.'
        ]
        row = 6
        sheet.set_column(0, 0, 5)
        sheet.set_column(1, 2, 13)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 18)
        sheet.set_column(5, 5, 6)
        sheet.set_column(7, 7, 12)
        sheet.set_column(9, 10, 12)
        sheet.set_column(9, 12, 12)
        sheet.set_column(12, 12, 16)
        for col_num, header in enumerate(headers):
            sheet.write(row, col_num, header, heading)
        row += 1
        total_qty_received = 0
        total_base_currency = 0
        total_landed_cost = 0
        total_combined_cost = 0
        purchase_registers = self.get_report_vals()
        for index, record in enumerate(purchase_registers, start=1):
            sheet.write(row, 0, index, center_align)
            sheet.write(row, 1, record['purchase_no'], left_align)
            sheet.write(row, 2, record['invoice_no'], left_align)
            sheet.write(row, 3, record['invoice_date'], date_format)
            sheet.write(row, 4, record['vendor_name'], left_align)
            sheet.write(row, 5, record['total_product_qty'], right_align)
            sheet.write(row, 6, record['qty_received'], right_align)
            sheet.write(row, 7, record['transfers'], left_align)
            sheet.write(row, 8, record['currency'], left_align)
            sheet.write(row, 9, record['trans_currency_with_symbol'], right_align)
            sheet.write(row, 10, record['base_currency'], right_align)
            sheet.write(row, 11, record['landed_cost'], right_align)
            sheet.write(row, 12, record['landed_cost'] + record['base_currency'], right_align)
            total_qty_received += record['qty_received']
            total_base_currency += record['base_currency']
            total_landed_cost += record['landed_cost']
            total_combined_cost += record['landed_cost'] + record['base_currency']
            row += 1
        sheet.merge_range(row, 0, row, 5, 'Total', heading)  # Writing 'Total' label
        sheet.merge_range(row, 7, row, 9, '', heading)
        sheet.write(row, 6, total_qty_received, heading)  # Total for qty_received
        sheet.write(row, 10, total_base_currency, heading)  # Total for base_currency
        sheet.write(row, 11, total_landed_cost, heading)  # Total for landed_cost
        sheet.write(row, 12, total_combined_cost, heading)
