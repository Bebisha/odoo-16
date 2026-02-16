import base64
from io import BytesIO
import xlsxwriter
from odoo import models, api
from datetime import datetime
from datetime import date
from odoo import models, fields,api,_


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_download_balance_summary_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Top 25 Clients By Sale')


        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A2:D2', 'Customer Balance Summary', title_format)


        worksheet.write_row('A4', [''] * 14)

        column_widths = [15, 25, 20, 20, 22, 20, 15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Corporate id', 'Customer Name', 'Customer Type',
                   'Amount [Entity Currency]', 'Foreign Amount', 'Base Currency']
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'center', 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'font_size': 10, })

        worksheet.write_row('A4', headers, header_format)
        odoo_je =[344,345,346,316,317,318,319,265,266,267,268,269,290,291,296,297,298,
                  299,334,335,336,337,332,333,338,339,117,118,119,120,97,98,99,100,
                  105,106,107,108,93,94,95,96,29,30,31,37,38,39,40,41,42,44,45,32,
                  33,34,35,36,27,28,80,23,24,25,26,21,22,17,18,19,20]

        kkk = [  344,345,346,316,317,318,319,282,283,280,281,278,279,276,277,274,275,
        272,273,245,246,243,244,241,242,239,240,265,266,267,268,269,290,291,
        296,297,298,299,334,335,336,337,332,333,338,339,117,118,119,120,97,98,99,
        100,105,106,107,108,93,94,95,96,29,30,31,37,38,39,40,41,42,44,45,32,33,
        34,35,36,27,28,80,23,24,25,26,21,22,17,18,19,20]

        print(odoo_je,"LLLLLLLLLL")
        print(len(odoo_je),"LLLLLLLLLL")


        invoices_lines = self.env['account.move.line'].search([
            ('move_type','=', 'entry'),('reconciled', '!=', True),
            ('company_id', 'in',self.env.company.ids)])
        new_inv = invoices_lines.mapped('id')
        # print("new_inv",new_inv)
        # print(len(new_inv),"pppppppp")
        # Find unmatched elements from both lists
        unmatched_elements = list(set(kkk) ^ set(odoo_je))

        # Print the result
        print("Unmatched elements:",unmatched_elements)
        print("Len Unmatched elements:",len(unmatched_elements))

        # difference1 = list(set(kkk) - set(new_inv))
        # print(difference1,"7777777777777")

        # Find the items that are in list2 but not in list1
        # difference2 = list(set(new_inv) - set(kkk))

        # Combine both differences into a single list
        # difference = difference1 + difference2
        # print(difference,"ppppppppppppppp")



        # print(invoices_lines.mapped('move_name'),"eeeeeeee")
        # print(len(invoices_lines.filtered(lambda x:x.parent_state == 'draft')),"draft")
        # print(len(invoices_lines.filtered(lambda x:x.parent_state == 'cancel')),"cancel")
        # print(len(invoices_lines.filtered(lambda x:x.parent_state == 'posted')),"posted")
        # print(invoices_lines.mapped('parent_state'),"bbbbbbbqqqqqqq")
        # print("invoices",invoices_lines.mapped('reconciled'))
        row = 4
        for line in invoices_lines:
            worksheet.write(row, 0, line.partner_id.contact_code or '', data_format)
            worksheet.write(row, 1, line.partner_id.name or '', data_format)
            # worksheet.write(row, 2, line.name or '', data_format)
            debit = line.debit if line.debit is not None else 0
            credit = line.credit if line.credit is not None else 0
            worksheet.write(row, 3, debit - credit or '', data_format)
            worksheet.write(row, 4, line.amount_currency or '0.0', data_format)
            worksheet.write(row, 5, line.partner_id.base_currency_id.name or '', data_format)
            row += 1

        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        # attachment = self.env['ir.attachment'].create({
        #     'name': f'Customer Balance Summary.xlsx',
        #     'type': 'binary',
        #     'datas': file_data,
        #     'res_model': 'customer.balance.summary',
        #     'res_id': self.id,
        #     'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        # })
        #
        # return {
        #     'type': 'ir.actions.act_url',
        #     'url': f'/web/content/{attachment.id}?download=true',
        #     'target': 'new',
        # }