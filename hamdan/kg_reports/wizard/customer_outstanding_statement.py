# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from datetime import datetime

from odoo.tools import image_data_uri
from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class CustomerOutstandingStatementWizard(models.TransientModel):
    """Outstanding Statement wizard."""

    _name = "customer.outstanding.statement.wizard"
    _description = "Customer Outstanding Statement Wizard"

    partners_ids = fields.Many2many('res.partner', string='Customer/Vendor')
    account_type = fields.Selection(
        [("asset_receivable", "Receivable"), ("liability_payable", "Payable"), ("both", "Receivable & Payable")],
        default="asset_receivable",
    )
    date_start = fields.Date()
    date_end = fields.Date(required=True, default=fields.Date.context_today)
    is_as_on_date = fields.Boolean("Reporting as on Date", default=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    @api.onchange('is_as_on_date')
    def onchange_start_date(self):
        if self.is_as_on_date:
            self.date_start = False

    def _get_report_values(self):
        out_list = []
        partners = self.partners_ids
        move_type = False
        debit = False
        credit = False

        if not partners:
            partners = self.env['res.partner'].search([])

        if self.account_type == 'asset_receivable':
            move_type = 'out_invoice'
        else:
            move_type = 'in_invoice'
        for partner in partners:
            partner_list = {
                'partner': partner.name
            }

            domain = [
                ('date', '<=', self.date_end),
                ('parent_state', '=', 'posted'),
                ('partner_id', '=', partner.id),
                ('account_id.account_type', 'in', ('asset_receivable', 'liability_payable')),
                ('account_id', 'in', [16, 59, 102, 145, 8, 51, 94, 137]),
                ('company_id', '=', self.company_id.id),
            ]
            if self.account_type != 'both':
                domain.append(('account_id.account_type', '=', self.account_type))

            if not self.is_as_on_date:
                domain.append(('date', '>=', self.date_start))

            invoice = self.env['account.move.line'].sudo().search(domain, order='date ASC').filtered(
                lambda l: l.move_id.payment_state in ['not_paid', 'partial'])

            invoice_list = []

            for i in invoice:
                # if i.account_id.name == 'Account Payable' or i.account_id.name == 'Account Receivable':
                diff = False
                d1 = False
                desc = i.name
                if i.move_id.move_type in ['in_invoice', 'out_invoice', 'out_refund', 'in_refund']:
                    if i.move_id.ref and i.move_id.desc:
                        desc = '%s, %s' % (i.move_id.ref, i.move_id.desc)
                    elif i.move_id.ref:
                        desc = i.move_id.ref
                    elif i.move_id.desc:
                        desc = i.move_id.desc
                    d1 = i.date_maturity.strftime('%d/%m/%Y')
                    d2 = datetime.today()
                    diff = datetime.strptime(d1, '%d/%m/%Y') - d2
                    diff = diff.days
                if i.move_id.move_type == 'entry' and not i.move_id.payment_id:
                    d1 = i.move_id.invoice_date_due.strftime('%d/%m/%Y')
                    d2 = datetime.today()
                    diff = datetime.strptime(d1, '%d/%m/%Y') - d2
                    diff = diff.days
                if i.move_id.move_type == 'entry' and i.move_id.payment_id:
                    diff = 0
                # if i.date_maturity:
                #     d1 = i.date_maturity.strftime('%d/%m/%Y')

                if i.account_id.account_type == 'asset_receivable':
                    debit = i.debit
                    credit = i.credit
                elif i.account_id.account_type == 'liability_payable':
                    credit = i.credit
                    debit = i.debit

                if i.journal_id.code == 'OPB':
                    amount_total = debit - credit
                else:

                    # amount_total = i.move_id.amount_total
                    amount_total = i.balance

                pdc_ids = i.move_id.pdc_payment_ids.filtered(lambda l: l.state in ['registered', 'deposited'])
                pd_linec_ids = pdc_ids.pdc_line_aml_ids.filtered(lambda l: l.inv_line_id == i)
                pdc_amount = sum(pd_linec_ids.mapped('allocated_amount'))

                invoice_list.append({
                    'doc_date': i.date.strftime('%d/%m/%Y'),
                    'doc_no': i.move_id.name,
                    'desc': desc or i.name,
                    'vendor_ref': i.move_id.vendor_reference,
                    'debit': i.debit,
                    'credit': i.credit,
                    'amount_untaxed': i.move_id.amount_untaxed_signed,
                    'amount_tax': i.move_id.amount_tax_signed,
                    'amount_total': i.balance,
                    'amount_residual': i.amount_residual,
                    'days_due': diff,
                    'pdc_amount': pdc_amount
                })
            invoice_list = [inv for inv in invoice_list if inv['amount_residual'] != 0]
            partner_list['invoice'] = invoice_list
            if partner_list['invoice']:
                out_list.append(partner_list)
        return out_list

    def get_unallocated_pdcs(self):
        unallocated_lst = []
        partners = self.partners_ids if self.partners_ids else self.env['res.partner'].search([])
        for partner in partners:
            unallocated_pdc = self.env['pdc.wizard'].search(
                [('partner_id', '=', partner.id), ('company_id', '=', self.company_id.id),
                 ('state', 'in', ['registered', 'deposited'])])
            # print(unallocated_pdc,"fffffsssssssssssssss")
            for pdc in unallocated_pdc:
                # if not pdc.kg_invoice_ids:
                unallocated_lst.append({
                    'name': pdc.name,
                    'partner': partner.name,
                    'amount': pdc.payment_amount,
                    'payment_date': pdc.due_date,
                    'invoices': ", ".join(pdc.kg_invoice_ids.mapped('name')),
                    'cheque_ref': pdc.reference,
                    'cheque_issued_bank': pdc.cheque_issued_bank,
                    'desc': pdc.memo
                })

        return unallocated_lst

    def button_export_pdf(self):

        lines = self._get_report_values()
        unallocated_pdcs = self.get_unallocated_pdcs()
        data = {
            'form': self.read()[0],
            'out_list': lines,
            'logo': self.company_id.logo and image_data_uri(self.company_id.logo),
            'unallocated_pdcs': unallocated_pdcs
        }
        return self.env.ref('kg_reports.outstanding_statement_action_print').report_action(None, data=data)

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
        report_name = 'Partner Outstanding Report'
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
        date_style = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'num_format': 'dd-MMM-yy',
            'bg_color': 'white',
            'border': 1,
            'valign': 'vcenter'
        })

        date = workbook.add_format({
            'align': 'center',
            'font_size': 20,
            'num_format': 'dd-MMM-yy',
            'border': 2,
            'bg_color': 'white'
        })

        sheet = workbook.add_worksheet("Partner Outstanding Report")

        align = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'border': 1,
            'bg_color': 'white',
            'bold': True
        })

        left_align = workbook.add_format({
            'font_size': 10,
            'align': 'left',
            'border': 1,
            'bg_color': 'white'
        })

        right_align = workbook.add_format({
            'font_size': 10,
            'align': 'right',
            'border': 1,
            'bg_color': 'white',
            'num_format': '0.000'
        })

        cell_format = workbook.add_format({
            'font_size': 10,
            'bg_color': 'white',
            'border': 1,
            'bold': True,
            'align': 'center'
        })

        heading = workbook.add_format({
            'font_size': 10,
            'align': 'center',
            'valign': 'vcenter',
            'border': 2,
            'bold': True,
            'bg_color': 'white'
        })

        head = workbook.add_format({
            'align': 'center',
            'bold': True,
            'font_size': 20,
            'valign': 'vcenter',
            'font_color': 'black',
            'bg_color': 'white',
            'border': 0,
        })

        plane = workbook.add_format({
            'bg_color': 'white'
        })

        txt = workbook.add_format({
            'align': 'center',
            'font_size': 10,
            'bg_color': 'white',
            'border': 2
        })
        sheet.set_column(0, 0, 2)
        sheet.set_column(1, 1, 10)
        sheet.set_column(2, 2, 20)
        sheet.set_column(3, 3, 35)
        if data.get('form').get('account_type') == 'liability_payable':
            sheet.set_column(4, 4, 25)
        sheet.set_column(6, 9, 15)
        sheet.set_row(2, 20)
        row = 7
        if data.get('form').get('account_type') == 'liability_payable':
            sheet.merge_range('B2:L5', 'Vendor Outstanding Report', head)
        elif data.get('form').get('account_type') == 'asset_receivable':
            sheet.merge_range('B2:L5', 'Customer Outstanding Report', head)
        else:
            sheet.merge_range('B2:L5', 'Partner Outstanding Report', head)
        lines = self._get_report_values()
        unallocated_pdcs = self.get_unallocated_pdcs()
        if lines:
            for line in lines:
                sheet.write(row - 1, 1, "Business  :  ", cell_format)
                sheet.merge_range(row - 1, 2, row - 1, 3, line['partner'], align)
                sheet.write(row, 1, 'Doc Date', heading)
                sheet.write(row, 2, 'Inv. No.', heading)
                sheet.write(row, 3, 'Description/Reference no.', heading)
                head_col = 4
                if data.get('form').get('account_type') == 'liability_payable' or data.get('form').get('account_type') == 'both':
                    sheet.write(row, head_col, 'Vendor Reference', heading)
                    head_col+=1
                sheet.write(row, head_col, 'Debit', heading)
                head_col += 1
                sheet.write(row, head_col, 'Credit', heading)
                head_col += 1
                sheet.write(row, head_col, 'Excl VAT Amt', heading)
                head_col += 1
                sheet.write(row, head_col, 'VAT Amt', heading)
                head_col += 1
                sheet.write(row, head_col, 'PDC Payment', heading)
                head_col += 1
                sheet.write(row, head_col, 'Total Amt', heading)
                head_col += 1
                sheet.write(row, head_col, 'Due amt', heading)
                head_col += 1
                sheet.write(row, head_col, 'Days Due', heading)
                total_debit = 0
                total_credit = 0
                total_exl_vat_amt = 0
                total_vat_amt = 0
                total_pdc_amt = 0
                total_due_amt = 0
                total_amt = 0
                row += 1
                for inv in line['invoice']:
                    sheet.write(row, 1, inv['doc_date'], date_style)
                    sheet.write(row, 2, inv['doc_no'], left_align)
                    sheet.write(row, 3, inv['desc'] if inv['desc'] else '', left_align)
                    sheet_col = 4
                    if data.get('form').get('account_type') == 'liability_payable' or data.get('form').get('account_type') == 'both':
                        sheet.write(row, sheet_col, inv['vendor_ref'] if inv['vendor_ref'] else '', left_align)
                        sheet_col+=1
                    sheet.write(row, sheet_col, inv['debit'], right_align)
                    sheet_col += 1
                    total_debit += inv['debit']
                    sheet.write(row, sheet_col, inv['credit'], right_align)
                    sheet_col += 1
                    total_credit += inv['credit']
                    sheet.write(row, sheet_col, inv['amount_untaxed'], right_align)
                    sheet_col += 1
                    total_exl_vat_amt += inv['amount_untaxed']
                    sheet.write(row, sheet_col, inv['amount_tax'], right_align)
                    sheet_col += 1
                    total_vat_amt += inv['amount_tax']
                    sheet.write(row, sheet_col, inv['pdc_amount'], right_align)
                    sheet_col += 1
                    total_pdc_amt += inv['pdc_amount']
                    sheet.write(row, sheet_col, inv['amount_total'], right_align)
                    sheet_col += 1
                    total_amt += inv['amount_total']
                    sheet.write(row, sheet_col, inv['amount_residual'], right_align)
                    sheet_col += 1
                    total_due_amt += inv['amount_residual']
                    sheet.write(row, sheet_col, inv['days_due'], right_align)
                    row += 1
                r_col = 3
                if data.get('form').get('account_type') == 'liability_payable' or data.get('form').get('account_type') == 'both':
                    r_col = 4
                sheet.merge_range(row, 1, row, r_col, "Total", align)
                sheet.write(row, r_col+1, total_debit, right_align)
                sheet.write(row, r_col+2, total_credit, right_align)
                sheet.write(row, r_col+3, total_exl_vat_amt, right_align)
                sheet.write(row, r_col+4, total_vat_amt, right_align)
                sheet.write(row, r_col+5, total_pdc_amt, right_align)
                sheet.write(row, r_col+6, total_amt, right_align)
                sheet.write(row, r_col+7, total_due_amt, right_align)

                row += 5
        if unallocated_pdcs:
            sheet.set_column(5, 5, 20)
            row += 1
            sheet.merge_range(row - 1, 2, row - 1, 8, 'PDC', head)
            row += 1
            sheet.write(row, 2, 'PDC Name', heading)
            sheet.write(row, 3, 'Partner', heading)
            sheet.write(row, 4, 'Date', heading)
            sheet.write(row, 5, 'Invoices', heading)
            sheet.write(row, 6, 'Cheque Ref', heading)
            sheet.write(row, 7, 'Cheque Issued Bank', heading)
            sheet.write(row, 8, 'Memo', heading)
            sheet.write(row, 9, 'Amount', heading)
            row += 1
            total_unallocated_amt = 0
            for unallocated in unallocated_pdcs:
                print(unallocated['cheque_ref'],"lllllllllsssssssssssss")
                sheet.write(row, 2, unallocated['name'], left_align)
                sheet.write(row, 3, unallocated['partner'], left_align)
                sheet.write(row, 4, unallocated['payment_date'], date_style)
                sheet.write(row, 5, unallocated['invoices'], left_align)
                sheet.write(row, 6, unallocated['cheque_ref'] if unallocated['cheque_ref'] else '', left_align)
                sheet.write(row, 7, unallocated['cheque_issued_bank'] if unallocated['cheque_issued_bank'] else '', left_align)
                sheet.write(row, 8, unallocated['desc'], left_align)
                sheet.write(row, 9, unallocated['amount'], right_align)
                total_unallocated_amt += unallocated['amount']
                row += 1
            sheet.merge_range(row, 2, row, 8, 'Total', align)
            sheet.write(row, 9, total_unallocated_amt, right_align)

        if not lines and not unallocated_pdcs:
            sheet.merge_range(row, 2, row, 6, 'No entries found for these partners ', align)
