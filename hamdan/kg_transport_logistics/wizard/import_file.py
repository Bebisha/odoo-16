import binascii
import tempfile
import xlrd
from odoo import models, fields, _
from odoo.exceptions import UserError


class ImportFile(models.TransientModel):
    _name = 'import.file'
    _description = 'Import File'

    xls_file = fields.Binary(string='File')
    transport_quotation_id = fields.Many2one('transport.quotation')

    def import_costing_sheet_lines(self):
        try:
            file_string = tempfile.NamedTemporaryFile(suffix=".xlsx")
            file_string.write(binascii.a2b_base64(self.xls_file))
            book = xlrd.open_workbook(file_string.name)
            sheet1 = book.sheet_by_index(0)

        except:
            raise UserError(_("Please choose the .xlsx file"))
        for sheet in book.sheets():
            try:
                headings = sheet.row_values(0)
                line_vals = []
                if sheet.name == 'Final File':
                    for row in range(14, sheet.nrows):
                        if row >= 14:
                            row_values = sheet.row_values(row)
                            line_vals.append((0, 0, {
                                'distance_km': row_values[0],
                                'mark_up_percentage': row_values[1],
                                'revenue_per_move_ro': row_values[2],
                                'operating_expense_per_move_ro': row_values[3],
                                'depreciation_per_move_ro': row_values[4],
                                'total_cost': row_values[5],
                                'net_profit_per_move_ro': row_values[6],
                                'profit_before_depreciation': row_values[7],
                                'profit_before_depreciation_perc': row_values[8],
                                'net_profit_perc': row_values[9],
                                'remarks': row_values[10],
                                'camp_move_calculation': row_values[11]
                            }))
                if line_vals:
                    line = self.transport_quotation_id.write({
                        'costing_sheet_line_ids': line_vals

                    })
            except IndexError:
                pass
