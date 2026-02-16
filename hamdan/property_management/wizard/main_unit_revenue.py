from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class MainUnitRevenueWizard(models.TransientModel):
    _name = 'main.unit.revenue.wizard'
    _description = 'main.unit.revenue.wizard'

    from_date = fields.Date(string="From Date")
    to_date = fields.Date(string="To Date")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def pdf_print_unit_revenue(self):
        if self.from_date and self.to_date:
            if self.from_date > self.to_date:
                raise ValidationError(_("Start Date must be less than End Date!"))

        data = {
            'form': self.read()[0],
            'property_dict': self.get_unit_revenue_lines(self.from_date, self.to_date),
        }

        return self.env.ref('property_management.action_main_unit_revenue_report').report_action(self, data=data)

    def get_unit_revenue_lines(self, from_date, to_date):
        res = []
        properties = self.env['property.master'].sudo().search([])
        # revenues = self.env['property.cont.account'].sudo().search(
        #     [('date', '>=', from_date), ('date', '<=', to_date)])


        for property in properties:
            draft_count = 0
            vacant_count = 0
            occupied_count = 0

            actual_amount = 0
            product_ids = []
            for line in property.unit_line:
                if line.state in ['vacant', 'occupied']:
                    draft_count += 1
                if line.state == 'vacant':
                    vacant_count += 1
                if line.state == 'occupied':
                    occupied_count += 1
                unit_product_id = line.product_id
                if unit_product_id not in product_ids:
                    product_ids.append(unit_product_id)
                unit_inv = self.env['account.move.line'].search(
                    [('move_type', '=', 'out_invoice'),
                     ('parent_state', '=', 'posted'),
                     ('invoice_date', '<=', self.to_date),
                     ('invoice_date', '>=', self.from_date),
                     ('product_id', '=', unit_product_id.id),
                     ])
                print(unit_inv, "________________________")
                if unit_inv:
                    actual_amount += sum(unit_inv.mapped('price_subtotal'))

            # for revenue in revenues:
            #     if revenue.cont_id.build_id == property:
            #         # actual_amount = 0
            #         actual_amount += revenue.revenue

            property_dict = {
                'pname': property.name,
                'draft_count': draft_count,
                'vacant_count': vacant_count,
                'occupied_count': occupied_count,
                # 'cheque_amount': cheque_amount,
                # 'cash_amount': cash_amount,
                'actual_amount': actual_amount
            }
            res.append(property_dict)
        return res

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        date_style = workbook.add_format(
            {'align': 'center', 'font_size': '12px', 'num_format': 'dd-MMM-yy', 'bg_color': 'white', 'bold': True,
             'border': 2, 'valign': 'vcenter'})
        date = workbook.add_format(
            {'align': 'center', 'font_size': '20px', 'num_format': 'dd-MMM-yy', 'border': 2, 'bg_color': 'white'})
        amount_format = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'border': 2, 'bg_color': 'white', 'num_format': '#,##0.000'})
        amount_format_yellow = workbook.add_format(
            {'align': 'center', 'font_size': '10px', 'border': 2, 'bg_color': 'yellow', 'num_format': '#,##0.000'})
        sheet = workbook.add_worksheet("Main Unit Collection Report")
        align = workbook.add_format({'font_size': '10px', 'align': 'center', 'border': 2, 'bg_color': 'white'})
        left_align = workbook.add_format({'font_size': '10px', 'align': 'left', 'border': 2, 'bg_color': 'white'})
        heading = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'valign': 'vcenter', 'border': 2, 'bold': True,
             'bg_color': 'white'})
        actual_amt = workbook.add_format(
            {'font_size': '10px', 'align': 'center', 'valign': 'vcenter', 'border': 2, 'bold': True,
             'bg_color': 'white', 'bg_color': 'yellow'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px', 'valign': 'vcenter', 'font_color': 'black',
             'bg_color': 'white'})
        head2 = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '15px', 'valign': 'vcenter', 'font_color': 'black',
             'bg_color': 'white'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px', 'bg_color': 'white', 'border': 2})
        sheet.set_column(0, 0, 2)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 13)
        sheet.set_column(6, 6, 12)
        sheet.set_row(1, 50)
        sheet.set_row(2, 40)
        sheet.set_row(4, 25)
        sheet.merge_range('A2:H2', self.env.company.name, head)
        sheet.merge_range('A3:H3', " Active Main Unit Summary Report", head2)
        sheet.merge_range('B4:D4', data['form']['from_date'], date_style)
        sheet.merge_range('E4:G4', data['form']['to_date'], date_style)
        sheet.write('B5', 'Sl No', heading)
        sheet.write('C5', 'Main Unit Name', heading)
        sheet.write('D5', 'Active', heading)
        sheet.write('E5', 'Occupied', heading)
        sheet.write('F5', 'Vacancy', heading)
        sheet.write('G5', 'Actual Amount', actual_amt)

        line = self.get_unit_revenue_lines(self.from_date, self.to_date)
        if line:
            index = 1
            row = 4
            col = 0
            active_total = 0
            vacant_total = 0
            occupied_total = 0
            actual_amount_total = 0

            for property in line:
                sheet.write(row + 1, col + 1, index, align)
                sheet.write(row + 1, col + 2, property['pname'], left_align)
                sheet.write(row + 1, col + 3, property['draft_count'], align)
                sheet.write(row + 1, col + 4, property['occupied_count'], align)
                sheet.write(row + 1, col + 5, property['vacant_count'], align)
                sheet.write(row + 1, col + 6, property['actual_amount'], amount_format_yellow)
                active_total += property['draft_count']
                occupied_total += property['occupied_count']
                vacant_total += property['vacant_count']
                actual_amount_total += property['actual_amount']
                row += 1
                index += 1
            sheet.merge_range(row + 1, col + 1, row + 1, col + 2, 'TOTAL', heading)
            sheet.write(row + 1, col + 3, active_total, heading)
            sheet.write(row + 1, col + 4, occupied_total, heading)
            sheet.write(row + 1, col + 5, vacant_total, heading)
            sheet.write(row + 1, col + 6, actual_amount_total, amount_format)
            row += 1
            sheet.merge_range(row + 1, col + 1, row + 1, col + 2, 'PERCENTAGE', heading)
            sheet.write(row + 1, col + 3, "100", heading)
            occupied_total_perc = (occupied_total / active_total) * 100
            vacant_total_perc = (vacant_total / active_total) * 100
            sheet.write(row + 1, col + 4, occupied_total_perc, amount_format)
            sheet.write(row + 1, col + 5, vacant_total_perc, amount_format)
            sheet.write(row + 1, col + 6, "100", heading)

    def xlsx_print_unit_revenue(self):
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
        report_name = 'Main Unit Revenue Report'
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
