from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class MainUnitCollectionWizard(models.TransientModel):
    _name = 'main.unit.collection.wizard'
    _description = 'main.unit.collection.wizard'

    from_date = fields.Date(string="From Date")
    to_date = fields.Date(string="To Date")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def pdf_print(self):
        if self.from_date and self.to_date:
            if self.from_date > self.to_date:
                raise ValidationError(_("Start Date must be less than End Date!"))
        data = {
            'form': self.read()[0],
        }

        return self.env.ref('property_management.action_main_unit_collection_report').report_action(self, data=data)

    # @api.model
    def get_collection_lines(self, form):
        res = []
        line_lst = []
        from_date = form['from_date']
        to_date = form['to_date']
        # payments = self.env['account.payment'].search(
        #     [('state', '=', 'posted'), ('date', '<=', to_date), ('date', '>=', from_date)])
        # move_ids = payments.mapped('move_id')
        # line_ids = move_ids.mapped('line_ids').filtered(lambda x:x.account_id.account_type in ['asset_receivable'])
        # print(line_ids,"fffffffssssssssssss")
        # for line in line_ids:
        #     print(line.matched_debit_ids.debit_move_id.name,"ddddddddddd")

        # line_ids.mapped('matched_credit_ids.credit_move_id.id')

        # from_date = datetime.strptime(form['from_date'], "%Y-%m-%d").date()
        # to_date = datetime.strptime(form['to_date'], "%Y-%m-%d").date()
        # print(type(from_date), "llllllllllllffffff")

        properties = self.env['property.master'].search([])
        tootttal = 0

        for property in properties:
            draft_count = 0
            vacant_count = 0
            occupied_count = 0
            actual_amount = 0
            product_ids = []
            payment_lst = []
            payment_obj = self.env['account.payment'].search([('property_id', '=', property.id),
                                                              ('date', '<=', to_date),
                                                              ('date', '>=', from_date),
                                                              ('state', '=', 'posted'),])
            cheque_amount = sum(payment_obj.filtered(lambda l: l.journal_id.type == 'bank').mapped('amount'))
            cash_amount = sum(payment_obj.filtered(lambda l: l.journal_id.type == 'cash').mapped('amount'))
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
                # unit_inv = self.env['account.move.line'].search(
                #     [('move_type', '=', 'out_invoice'),
                #      ('parent_state', '=', 'posted'),
                #      ('invoice_date', '<=', to_date),
                #      ('invoice_date', '>=', from_date),
                #      ('product_id', '=', unit_product_id.id),
                #      ])
                #
                # if unit_inv:
                #     unit_inv_ids = unit_inv.mapped('move_id')
                #     print(unit_inv_ids.mapped('name'),"ffffffff")
                #     for inv in unit_inv_ids:
                #         line_id = inv.mapped('line_ids').filtered(
                #             lambda x: x.account_id.account_type in ['asset_receivable'])
                #         payment_ids = line_id.matched_credit_ids.credit_move_id.move_id.payment_id
                #
                #         if payment_ids:
                #             if payment_ids not in payment_lst:
                #                 payment_lst.append(payment_ids)
                #                 cheque_amount += sum(
                #                     payment_ids.filtered(lambda l: l.journal_id.type == 'bank').mapped('amount'))
                #                 cash_amount += sum(
                #                     payment_ids.filtered(lambda l: l.journal_id.type == 'cash').mapped('amount'))

            property_dict = {
                'pname': property.name,
                'draft_count': draft_count,
                'vacant_count': vacant_count,
                'occupied_count': occupied_count,
                'cheque_amount': cheque_amount,
                'cash_amount': cash_amount,
                'actual_amount': actual_amount
            }
            res.append(property_dict)
        return res

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        date_style = workbook.add_format(
            {'align': 'center', 'font_size': 12, 'num_format': 'dd-MMM-yy', 'bg_color': 'white', 'bold': True,
             'border': 2, 'valign': 'vcenter'})
        date = workbook.add_format(
            {'align': 'center', 'font_size': 20, 'num_format': 'dd-MMM-yy', 'border': 2, 'bg_color': 'white'})

        sheet = workbook.add_worksheet("Main Unit Collection Report")
        align = workbook.add_format({'font_size': 10, 'align': 'center', 'border': 2, 'bg_color': 'white'})
        left_align = workbook.add_format({'font_size': 10, 'align': 'left', 'border': 2, 'bg_color': 'white'})
        cell_format = workbook.add_format({'font_size': 10, 'bg_color': 'white'})
        heading = workbook.add_format(
            {'font_size': 10, 'align': 'center', 'valign': 'vcenter', 'border': 2, 'bold': True,
             'bg_color': 'white'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': 20, 'valign': 'vcenter', 'font_color': 'black',
             'bg_color': 'white'})
        plane = workbook.add_format({'bg_color': 'white'})
        txt = workbook.add_format({'align': 'center', 'font_size': 10, 'bg_color': 'white', 'border': 2})
        sheet.set_column(0, 0, 2)
        sheet.set_column(1, 1, 5)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 6, 8)
        sheet.set_column(7, 10, 15)
        sheet.set_row(1, 50)
        sheet.set_row(2, 20)
        sheet.set_row(4, 25)
        sheet.merge_range('B2:J2', 'Active Main Unit Collection Report', head)
        sheet.merge_range('B3:E3', self.from_date, date_style)
        sheet.merge_range('F3:J3', self.to_date, date_style)
        sheet.write('B5', 'Sl No', heading)
        sheet.write('C5', 'Main Unit Name', heading)
        sheet.write('D5', 'Active', heading)
        sheet.write('E5', 'Occupied', heading)
        sheet.write('F5', 'Vacancy', heading)
        sheet.write('G5', 'Actual Amount', heading)
        sheet.write('H5', 'Cash Collection', heading)
        sheet.write('I5', 'Cheque Collection', heading)
        sheet.write('J5', 'Total Collection', heading)

        line = self.get_collection_lines(data['form'])
        if line:
            index = 1
            row = 4
            col = 0
            draft_total = 0
            vacant_total = 0
            occupied_total = 0
            actual_amount_total = 0
            cheque_amount_total = 0
            cash_amount_total = 0
            sum_of_total = 0

            for property in line:
                total = property['cheque_amount'] + property['cash_amount']
                sheet.write(row + 1, col + 1, index, align)
                sheet.write(row + 1, col + 2, property['pname'], left_align)
                sheet.write(row + 1, col + 3, property['draft_count'], align)
                sheet.write(row + 1, col + 4, property['occupied_count'], align)
                sheet.write(row + 1, col + 5, property['vacant_count'], align)
                sheet.write(row + 1, col + 6, property['actual_amount'], align)
                sheet.write(row + 1, col + 7, property['cash_amount'], align)
                sheet.write(row + 1, col + 8, property['cheque_amount'], align)
                sheet.write(row + 1, col + 9, total, align)
                draft_total += property['draft_count']
                vacant_total += property['vacant_count']
                occupied_total += property['occupied_count']
                actual_amount_total += property['actual_amount']
                cheque_amount_total += property['cheque_amount']
                cash_amount_total += property['cash_amount']
                sum_of_total += total
                row += 1
                index += 1
            sheet.merge_range(row + 1, col + 1, row + 1, col + 2, 'TOTAL', heading)
            sheet.write(row + 1, col + 3, draft_total, heading)
            sheet.write(row + 1, col + 4, occupied_total, heading)
            sheet.write(row + 1, col + 5, vacant_total, heading)
            sheet.write(row + 1, col + 6, actual_amount_total, heading)
            sheet.write(row + 1, col + 7, cash_amount_total, heading)
            sheet.write(row + 1, col + 8, cheque_amount_total, heading)
            sheet.write(row + 1, col + 9, sum_of_total, heading)
            sheet.merge_range(row + 2, col + 0, row + 2, col + 9, '', plane)
            sheet.set_row(row + 2, 200)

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
        report_name = 'Main Unit Collection Report'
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
