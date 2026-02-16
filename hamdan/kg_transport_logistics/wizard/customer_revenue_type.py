from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class CustomerRevenueType(models.TransientModel):
    _name = "customer.revenue.type"

    date = fields.Date('Date', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company.id)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        date_style = workbook.add_format(
            {'align': 'center', 'num_format': 'dd/mm/yyyy',
             'valign': 'vcenter', 'bold': True, })
        sheet = workbook.add_worksheet("Customer Revenue Type Report")
        cell_format = workbook.add_format({'font_size': '10px', 'border': 2, })
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'valign': 'vcenter', 'font_color': 'red',
             'border': 2, 'bg_color': '#d7e3f7'})
        bold = workbook.add_format(
            {'align': 'left', 'bold': True, 'valign': 'vcenter', 'font_color': 'black',
             'border': 2, })
        sheet.set_column(0, 0, 20)
        sheet.set_column(1, 1, 25)
        sheet.set_column(2, 2, 15)
        sheet.write(0, 2, self.date, date_style)
        sheet.write(1, 0, 'Customer Name', head)
        sheet.write(1, 1, 'Customer Revenue Type', head)
        sheet.write(1, 2, 'Amount', head)
        services = self.env['transport.quotation'].search([
            ('state', '=', 'service_order'),
            ('company_id', '=', self.company_id.id),
            ('date', '=', self.date)
        ])
        row = 2

        services_by_customer_name = {}
        total_all_customers = 0

        for service in services:
            if service.quotation_type_id:
                customer_name = service.partner_id.name
                quotation_type_name = service.quotation_type_id.name or ''
                amount_total = service.amount_total

                if customer_name not in services_by_customer_name:
                    services_by_customer_name[customer_name] = {
                        'quotation_types': [],
                        'total_amount': 0
                    }

                services_by_customer_name[customer_name]['quotation_types'].append((quotation_type_name, amount_total))
                services_by_customer_name[customer_name]['total_amount'] += amount_total  # Accumulate total amount

                total_all_customers += amount_total

        for customer_name, data in services_by_customer_name.items():
            quotation_types = data['quotation_types']

            sheet.write(row, 0, customer_name, cell_format)

            for quotation_type, amount in quotation_types:
                sheet.write(row, 1, quotation_type, cell_format)
                sheet.write(row, 2, amount, cell_format)
                row += 1

        sheet.write(row, 1, 'Total', bold)
        sheet.write(row, 2, total_all_customers, cell_format)

    def print_xlsx_report(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_modeaccount.movel': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Customer Revenue Type Report'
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
