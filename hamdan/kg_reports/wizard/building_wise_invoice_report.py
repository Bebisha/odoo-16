# -*- coding: utf-8 -*-

# from odoo.exceptions import ValidationError
from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class BuildingWiseInvoiceReport(models.TransientModel):
    _name = 'building.wise.invoice.report'
    _description = "Building Wise Invoice Report"

    #
    # date_from = fields.Date(string="Date From", required=True)
    # date_to = fields.Date(string="Date To", required=True)
    @api.model
    def year_selection(self):
        year = 2010
        year_list = []
        today = datetime.today().year
        while year != today + 2:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))
    month = fields.Selection([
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

    property_id = fields.Many2one('property.master', string="Property")
    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    # @api.onchange('date_from', 'date_to')
    # def onchange_date(self):
    #     if (self.date_from and self.date_to) and (self.date_from > self.date_to):
    #         raise ValidationError("Choose a valid period")

    def get_report_line(self):
        inv_lines = self.env['account.move.line'].sudo().search(
            [('move_id.property_contract_id', '!=', False), ('parent_state', '=', 'posted'),
             ('move_id.move_type', '=', 'out_invoice')], order='id ASC').filtered(
            lambda x: x.move_id.invoice_date_due.month == int(self.month) and
                      x.move_id.invoice_date_due.year == int(self.year) and
                      x.move_id.property_contract_id.state not in ['draft', 'post'] and
                      x.move_id.property_contract_id.company_id == self.company_id)
        # if self.property_id:
        #     invoice_lines = invoice_lines.filtered(
        #         lambda x: x.move_id.property_contract_id.build_id == self.property_id)
        idemp_invoice = self.env['account.move.line'].sudo().search(
            [('move_id.rental_status', '=', 'current'), ('move_id.move_type', '=', 'out_invoice'),
             ('parent_state', '=', 'posted'), ('company_id', '=', self.company_id.id)]).filtered(
            lambda x: x.move_id.invoice_date_due.month == int(self.month) and
                      x.move_id.invoice_date_due.year == int(self.year))

        invoice_lst = list(set(idemp_invoice.ids + inv_lines.ids))
        invoice_lines = self.env['account.move.line'].sudo().browse(invoice_lst)

        # buildings = invoice_lines.mapped('move_id').property_contract_id.mapped('build_id')
        buildings = self.property_id if self.property_id else self.env['property.master'].search([])
        building_wise_report = []
        for building in buildings:
            build_wise_data = {
                'build_id': building.name,
                'unit': []
            }
            unitlst = []
            for unit in building.unit_line:
                unit_product = unit.product_id
                filtered_invoices = invoice_lines.filtered(
                    lambda x: x.product_id == unit_product and x.product_id.id != False)
                for filtered_invoice in filtered_invoices:
                    unit_obj = self.env['property.unit'].search(
                        [('product_id', '=', filtered_invoice.product_id.id)])
                    # revenue_obj = filtered_invoice.move_id.property_contract_id.account_line.filtered(lambda x: x.move_id == filtered_invoice.move_id)
                    status = dict(unit_obj.fields_get(allfields=['state'])['state']['selection'])[unit_obj.state]
                    unit_info = {
                        'unit_id': unit_obj.name,
                        'tenant': filtered_invoice.partner_id.name,
                        'status': status,
                        'inv_amt': filtered_invoice.price_total,
                        'inv_no': filtered_invoice.move_id.name,
                        'rent': filtered_invoice.price_subtotal
                    }
                    unitlst.append(unit_info)
                build_wise_data['unit'] = unitlst
            building_wise_report.append(build_wise_data)
        return building_wise_report

        # tenant_list = []
        # if self.property_id:
        #     invoice_id = self.env['property.contract'].sudo().search(
        #         [('state', '=', 'progres'), ('build_id', '=', self.property_id.id),
        #          ('company_id', '=', self.company_id.id)])
        #     build_wise = {
        #         'build_id': self.property_id.name,
        #         'units': []
        #     }
        #     if invoice_id:
        #         for invoice in invoice_id:
        #             units = []
        #
        #             # if (invoice.con_date.month == int(self.month)) and (invoice.con_date.year == int(self.year)):
        #             name = invoice.name
        #             count = 0
        #             for unit_line in invoice.unit_line:
        #                 unit_id = unit_line.unit_id.name
        #                 tenant = invoice.customer_id.name
        #                 status = dict(unit_line.unit_id.fields_get(allfields=['state'])['state']['selection'])[
        #                     unit_line.unit_id.state]
        #                 rent = unit_line.list_rent
        #                 count += 1
        #                 unit_info = {
        #                     'count': count,
        #                     'unit_id': unit_id,
        #                     'tenant': tenant,
        #                     'status': status,
        #                     'rent': rent
        #                 }
        #                 units.append(unit_info)
        #             inv_name = ""
        #             post_value = 0
        #             collection = self.env['account.move'].search(
        #                 [('property_contract_id', '=', invoice.id), ('move_type', '=', 'out_invoice')],
        #                 order='id ASC').filtered(
        #                 lambda x: x.invoice_date_due.month == int(self.month) and x.invoice_date_due.year == int(
        #                     self.year) and x.state == 'posted')
        #             for col in collection:
        #                 rent_val = invoice.account_line.filtered(lambda x: x.move_id == col)
        #                 inv_name = col.name
        #                 inv_amt = col.amount_total
        #                 post_value += col.amount_total
        #
        #                 nm = {
        #                     name: {
        #                         'unit_line': units,
        #                         'inv_name': inv_name,
        #                         'inv_amt': inv_amt,
        #                         'post_value': post_value,
        #                         'rent_val': rent_val.rent_per_month
        #                     }
        #                 }
        #                 build_wise['units'].append(nm)
        #         tenant_list.append(build_wise)
        # else:
        #     property_id = self.env['property.master'].search([])
        #     for property in property_id:
        #         invoice_id = self.env['property.contract'].search(
        #             [('state', '=', 'progres'), ('build_id', '=', property.id),
        #              ('company_id', '=', self.company_id.id)])
        #         build_wise = {
        #             'build_id': property.name,
        #             'units': []
        #         }
        #         if invoice_id:
        #             for invoice in invoice_id:
        #                 units = []
        #
        #                 # if (invoice.con_date.month == int(self.month)) and (invoice.con_date.year == int(self.year)):
        #                 name = invoice.name
        #                 count = 0
        #                 for unit_line in invoice.unit_line:
        #                     unit_id = unit_line.unit_id.name
        #                     tenant = invoice.customer_id.name
        #                     status = dict(unit_line.unit_id.fields_get(allfields=['state'])['state']['selection'])[
        #                         unit_line.unit_id.state]
        #                     rent = unit_line.list_rent
        #                     count += 1
        #                     unit_info = {
        #                         'count': count,
        #                         'unit_id': unit_id,
        #                         'tenant': tenant,
        #                         'status': status,
        #                         'rent': rent
        #                     }
        #                     units.append(unit_info)
        #                 # nm = {
        #                 #     name: {
        #                 #         'unit_line': units
        #                 #     }
        #                 # }
        #                 inv_name = ""
        #                 post_value = 0
        #                 # collection = self.env['account.move'].search(
        #                 #     [('property_contract_id', '=', invoice.id), ('move_type', '=', 'out_invoice')], order='id ASC').filtered(
        #                 #     lambda x: x.date.month == int(self.month) and x.date.year == int(
        #                 #         self.year) and x.state == 'posted')
        #                 collection = invoice.account_line.mapped('move_id').filtered(
        #                     lambda x: x.invoice_date_due.month == int(
        #                         self.month) and x.invoice_date_due.year == int(
        #                         self.year) and x.state == 'posted')
        #                 for col in collection:
        #                     rent_val = invoice.account_line.filtered(lambda x: x.move_id == col)
        #
        #                     # if col.state == 'posted':
        #                     #         if (collection.date.month == int(self.month)) and (
        #                     #                 collection.date.year == int(self.year)):
        #                     inv_name = col.name
        #                     inv_amt = col.amount_total
        #                     post_value += col.amount_total
        #
        #                     nm = {
        #                         name: {
        #                             'unit_line': units,
        #                             'inv_name': inv_name,
        #                             'inv_amt': inv_amt,
        #                             'post_value': post_value,
        #                             'rent_val': rent_val.rent_per_month
        #                         }
        #                     }
        #                     build_wise['units'].append(nm)
        #             if build_wise['units']:
        #                 tenant_list.append(build_wise)
        # return tenant_list

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Building Wise Report')
        heading = workbook.add_format(
            {'bold': True, 'font_size': 16, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        head = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'text_wrap': True, 'bold': True})
        head_center = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True, 'bold': True})
        total_amt = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'right', 'text_wrap': True, 'bold': True,
             "num_format": "0.000"})
        head_align = workbook.add_format(
            {'border': 1, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        align_left = workbook.add_format({'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'border': 1})
        align_center = workbook.add_format({'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'border': 1})
        align_right = workbook.add_format(
            {'font_size': 10, 'valign': 'vcenter', 'align': 'right', 'border': 1, "num_format": "0.000"})

        sheet.merge_range('B2:I3', "Building Wise Invoice Details", heading)
        row = 4
        col = 1
        month_names = {
            '1': 'January', '2': 'February', '3': 'March', '4': 'April', '5': 'May', '6': 'June',
            '7': 'July', '8': 'August', '9': 'September', '10': 'October', '11': 'November', '12': 'December'
        }
        sheet.merge_range(row, col, row, col + 1, "Month: %s - %s" % (month_names.get(self.month, ''), self.year), head)

        sheet.set_column(1, 1, 7)
        sheet.set_column(2, 2, 13)
        sheet.set_column(3, 3, 13)
        sheet.set_column(4, 4, 13)
        sheet.set_column(5, 5, 13)
        sheet.set_column(6, 6, 13)
        sheet.set_column(7, 7, 10)
        sheet.set_column(8, 8, 15)
        sheet.set_column(9, 9, 15)
        sheet.set_column(10, 10, 15)
        sheet.set_column(11, 11, 15)

        lines = self.get_report_line()
        if lines:
            for line in lines:
                sheet.merge_range(row + 1, col, row + 1, col + 1, "Building Name :", head)
                sheet.merge_range(row + 1, col + 2, row + 1, col + 7, line['build_id'], head)
                sheet.write(row + 3, col, "Sl No.", head_align)
                sheet.write(row + 3, col + 1, "Unit Name", head_align)
                sheet.merge_range(row + 3, col + 2, row + 3, col + 5, "Tenant Name", head_align)
                sheet.write(row + 3, col + 6, "Status", head_align)
                sheet.write(row + 3, col + 7, "Rent", head_align)
                sheet.write(row + 3, col + 8, "Inv. No", head_align)
                sheet.write(row + 3, col + 9, "Inv. Amt", head_align)
                sheet.write(row + 3, col + 10, "Post Value", head_align)

                index = 0
                total_rent = 0
                total_inv = 0

                for unit_line in line['unit']:
                    index += 1
                    sheet.write(row + 4, col, index, align_center)
                    sheet.write(row + 4, col + 1, unit_line['unit_id'] or '', align_center)
                    sheet.merge_range(row + 4, col + 2, row + 4, col + 5, unit_line['tenant'] or '', align_left)
                    sheet.write(row + 4, col + 6, unit_line['status'] or '', align_center)
                    # rent = float(unit_line['inv_amt']) if unit_line['inv_amt'] else 0.0
                    sheet.write(row + 4, col + 7, unit_line['rent'], align_right)
                    total_rent += unit_line['rent']
                    sheet.write(row + 4, col + 8, unit_line['inv_no'] or '', align_center)
                    inv_amt = float(unit_line['inv_amt']) if unit_line['inv_amt'] else 0.0
                    sheet.write(row + 4, col + 9, inv_amt, align_right)
                    total_inv += inv_amt
                    sheet.write(row + 4, col + 10, inv_amt, align_right)

                    row += 1

                sheet.write(row + 5, col, 'Total', head_center)
                sheet.write(row + 5, col + 1, '', head)
                sheet.write(row + 5, col + 2, '', head)
                sheet.write(row + 5, col + 3, '', head)
                sheet.write(row + 5, col + 4, '', head)
                sheet.write(row + 5, col + 5, '', head)
                sheet.write(row + 5, col + 6, 'Total Rent', head_center)
                sheet.write(row + 5, col + 7, total_rent, total_amt)
                sheet.write(row + 5, col + 8, 'Total Inv', head_center)
                sheet.write(row + 5, col + 9, total_inv, total_amt)

                row += 8
        else:
            sheet.merge_range(row + 2, col, row + 2, col + 8, "Property doesn't have any entries", head)
        # sheet = workbook.add_worksheet('Building Wise Invoice Report')
        # heading = workbook.add_format(
        #     {'bold': True, 'font_size': 16, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        # head = workbook.add_format(
        #     {'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'text_wrap': True, 'bold': True})
        # head_center = workbook.add_format(
        #     {'font_size': 10, "num_format": "0.000", 'valign': 'vcenter', 'align': 'center', 'text_wrap': True,
        #      'bold': True})
        # total_amt = workbook.add_format(
        #     {'font_size': 10, "num_format": "0.000", 'valign': 'vcenter', 'align': 'right', 'text_wrap': True,
        #      'bold': True})
        #
        # head_align = workbook.add_format(
        #     {'border': 1, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'text_wrap': True})
        # align_left = workbook.add_format(
        #     {'font_size': 10, 'valign': 'vcenter', 'align': 'left', 'border': 1})
        # align_center = workbook.add_format(
        #     {'font_size': 10, 'valign': 'vcenter', 'align': 'center', 'border': 1})
        # align_right = workbook.add_format(
        #     {'font_size': 10, "num_format": "0.000", 'valign': 'vcenter', 'align': 'right', 'border': 1})
        # sheet.merge_range('B2:I3', "Building Wise Invoice Details", heading)
        #
        # row = 4
        # col = 1
        # month_names = {
        #     '1': 'January',
        #     '2': 'February',
        #     '3': 'March',
        #     '4': 'April',
        #     '5': 'May',
        #     '6': 'June',
        #     '7': 'July',
        #     '8': 'August',
        #     '9': 'September',
        #     '10': 'October',
        #     '11': 'November',
        #     '12': 'December'
        # }
        # sheet.merge_range(row, col, row, col + 1, "Month: %s - %s" % (month_names.get(self.month, ''), self.year), head)
        #
        # sheet.set_column(1, 1, 7)
        # sheet.set_column(2, 2, 13)
        # sheet.set_column(3, 3, 13)
        # sheet.set_column(4, 4, 13)
        # sheet.set_column(5, 5, 13)
        # sheet.set_column(6, 6, 13)
        # sheet.set_column(7, 7, 10)
        # sheet.set_column(8, 8, 15)
        # sheet.set_column(9, 9, 15)
        # sheet.set_column(10, 10, 15)
        # sheet.set_column(11, 11, 15)
        #
        # lines = self.get_report_line()
        # if lines:
        #     for line in lines:
        #         sheet.merge_range(row + 1, col, row + 1, col + 1, "Building Name :", head)
        #         sheet.merge_range(row + 1, col + 2, row + 1, col + 7, line['build_id'], head)
        #         sheet.write(row + 3, col, "Sl No.", head_align)
        #         sheet.write(row + 3, col + 1, "Unit Name", head_align)
        #         sheet.merge_range(row + 3, col + 2, row + 3, col + 5, "Tenant Name", head_align)
        #         sheet.write(row + 3, col + 6, "Status", head_align)
        #         sheet.write(row + 3, col + 7, "Rent", head_align)
        #         sheet.write(row + 3, col + 8, "Inv. No", head_align)
        #         sheet.write(row + 3, col + 9, "Inv. Amt", head_align)
        #         sheet.write(row + 3, col + 10, "Post Value", head_align)
        #
        #         index = 0
        #         total_rent = 0
        #         total_inv = 0
        #         for unit_line in line['units']:
        #
        #             for unit in unit_line:
        #                 for rec in unit_line[unit]['unit_line']:
        #                     index += 1
        #
        #                     sheet.write(row + 4, col, index, align_center)
        #                     sheet.write(row + 4, col + 1, rec['unit_id'] or '', align_center)
        #                     sheet.merge_range(row + 4, col + 2, row + 4, col + 5, rec['tenant'] or '', align_left)
        #                     sheet.write(row + 4, col + 6, rec['status'] or '', align_center)
        #                     sheet.write(row + 4, col + 7, rec['rent'], align_right)
        #                     total_rent += rec['rent']
        #                     if rec['count'] == 1:
        #                         sheet.write(row + 4, col + 8, unit_line[unit]['inv_name'] or '', align_center)
        #                         sheet.write(row + 4, col + 9, unit_line[unit]['inv_amt'] or '', align_right)
        #                         total_inv += unit_line[unit]['inv_amt']
        #                         sheet.write(row + 4, col + 10, unit_line[unit]['inv_amt'] or '', align_right)
        #                     elif rec['count'] > 1:
        #                         sheet.write(row + 4, col + 8, '', align_left)
        #                         sheet.write(row + 4, col + 9, '', align_left)
        #                         sheet.write(row + 4, col + 10, '', align_left)
        #
        #                     row += 1
        #         sheet.write(row + 5, col, 'No. Of ', head_center)
        #         sheet.write(row + 5, col + 1, index, head)
        #         sheet.write(row + 5, col + 2, 'No of.', head_center)
        #         sheet.write(row + 5, col + 3, '', head)
        #         sheet.write(row + 5, col + 4, 'No. Of HTG ', head_center)
        #         sheet.write(row + 5, col + 3, '', head)
        #
        #         sheet.write(row + 5, col + 6, 'Total Rent', head_center)
        #         sheet.write(row + 5, col + 7, total_rent, total_amt)
        #         sheet.write(row + 5, col + 8, 'Total Inv', head_center)
        #         sheet.write(row + 5, col + 9, total_inv, total_amt)
        #         row += 8
        # else:
        #     sheet.merge_range(row + 2, col, row + 2, col + 8, "Property doesn't have any entries", head)

    def print_xlsx(self):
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
        report_name = 'Building Wise Invoice Report'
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
