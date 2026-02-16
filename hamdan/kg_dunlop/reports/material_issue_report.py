from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields
from odoo.tools.misc import xlsxwriter


class MaterialIssueReport(models.Model):
    _name = "kg.material.issue.report"
    _description = "Kg Material Issue Report"

    date_from = fields.Date("Start Date", required=True)
    date_to = fields.Date("End Date", required=True)
    company_id = fields.Many2one('res.company', string="Organization", help='company', required=True,
                                 default=lambda self: self.env.company)
    product_category_id = fields.Many2one('product.category', string="Product Category")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    vehicle_id = fields.Many2one('fleet.vehicle', string="Vehicle")

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        # Define formats
        common_format = {
            'align': 'center',
            'font_size': 10,
            'bg_color': 'white',
            'border': 1,
            'text_wrap': True,
        }
        date_style = workbook.add_format({**common_format, 'num_format': 'dd-mm-yyyy', 'border': 0})
        date = workbook.add_format({**common_format, 'num_format': 'dd-mm-yyyy'})
        align = workbook.add_format(common_format)
        details = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': 'white'
        })
        heading = workbook.add_format({
            'font_size': 12,
            'align': 'center',
            'bold': True,
            'bg_color': 'white',
            'border': 2
        })
        head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 20,
            'bg_color': 'white'
        })
        plane = workbook.add_format({'bg_color': 'white'})
        txt = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'bold': True,
            'bg_color': 'white'
        })
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': 'white'})

        # Create worksheet
        sheet = workbook.add_worksheet("Material Issue")

        # Write common fields
        sheet.merge_range('B1:L5', 'MATERIAL ISSUE REPORT', head)
        sheet.merge_range('B6:F9', 'Organisation: %s' % (data['form']['company_id'][1]), bold)
        sheet.merge_range('G6:L9', 'Period: %s -%s' % (
            self.date_from.strftime('%d/%m/%Y'), self.date_to.strftime('%d/%m/%Y')), bold)

        # Set column widths
        sheet.set_column(1, 1, 5)
        sheet.set_column(2, 2, 25)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 45)
        sheet.set_column(5, 5, 30)
        sheet.set_column(6, 6, 8)
        sheet.set_column(10, 10, 32)

        # Define domain
        domain = [('picking_type_id.is_material_issue', '=', True),
                  ('scheduled_date', '>=', self.date_from),
                  ('scheduled_date', '<=', self.date_to),
                  ('state', '=', 'done')]

        if self.vehicle_id:
            domain.append(('vehicle_id', '=', self.vehicle_id.id))
        if self.property_id:
            domain.append(('location_dest_id', '=', self.property_id.property_location.id))
        if self.unit_id:
            domain.append(('location_dest_id', '=', self.unit_id.unit_location.id))
        # if self.branch_id:
        #     domain.append(('branch_id', '=', self.branch_id.id))

        material_issue = self.env['stock.picking'].search(domain)
        is_transport = self.company_id.transport
        is_real_estate = self.company_id.real_estate

        # Write product category and other details based on the wizard
        if self.product_category_id:
            sheet.write('B8', 'Product Category:', plane)
            sheet.write('D8', data['form']['product_category_id'][1], plane)
            sheet.merge_range('E8:J9', '', plane)


        # Table headers
        headers = ['Sl No', 'Issue no', 'Issue Date', 'Product', 'Product Category', 'Uom', 'Qty', 'Rate', 'Value']
        for col_num, header in enumerate(headers, 1):
            sheet.write(9, col_num, header, heading)
        if is_transport:
            sheet.write(9, col_num + 1, 'Vehicle', heading)
            sheet.write(9, col_num + 2, 'Branch', heading)
        if is_real_estate:
            sheet.write(9, col_num + 1, 'Unit', heading)
        # Fill table rows
        index = 1
        row = 10
        total_value = 0
        col = 0
        for rec in material_issue:
            for stock in rec.move_ids_without_package:
                qty = stock.product_uom_qty
                rate = stock.product_id.standard_price
                value = qty * rate

                sheet.write(row, 1, index, align)
                sheet.write(row, 2, rec.name, details)
                sheet.write(row, 3, rec.scheduled_date.strftime('%d/%m/%Y'), align)
                sheet.write(row, 4, stock.product_id.display_name, details)
                sheet.write(row, 5, stock.product_id.categ_id.name, details)
                sheet.write(row, 6, stock.product_uom.name, align)
                sheet.write(row, 7, qty, align)
                sheet.write(row, 8, rate, align)
                sheet.write(row, 9, value, align)
                if is_transport:
                    sheet.write(row, 10, rec.vehicle_id.license_plate or '', align)
                    sheet.write(row, 11, rec.branch_id.name or '', align)
                if is_real_estate:
                    mr = rec.mr_id or rec.requisition_picking_id
                    unit = rec.unit_id.display_name if rec.unit_id else (mr.issue_location.display_name if mr else '')
                    sheet.write(row, 10, unit or '',align)

                total_value += value
                row += 1
                index += 1

        # Grand total
        sheet.write(row, 7, 'Grand Total', txt)
        sheet.write(row, 9, total_value, txt)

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
        report_name = 'Material Issue Report'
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
