from base64 import encodebytes
from datetime import datetime
from io import BytesIO

from odoo import models, fields

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class CustomerDetailsXlsxReport(models.TransientModel):
    _name = "customer.details"
    _description = "Customer Details"

    partner_ids = fields.Many2many('res.partner', string="Customer")
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Customer Details')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})
        neg_align = workbook.add_format({'border': 1, 'font_size': 10, 'font_color': 'red'})

        sheet.set_column(0, 0, 45)
        sheet.set_column(1, 1, 50)
        sheet.set_column(2, 2, 30)
        sheet.set_column(3, 3, 10)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 20)
        sheet.set_column(6, 6, 20)
        sheet.set_column(7, 7, 20)
        sheet.set_column(8, 8, 25)
        sheet.set_column(9, 9, 20)
        sheet.set_column(10, 10, 13)
        sheet.set_column(11, 11, 13)
        sheet.set_column(12, 12, 15)
        sheet.set_column(13, 13, 20)
        sheet.set_column(14, 14, 10)
        sheet.set_column(15, 15, 20)

        sheet.write('A1', 'Search Key', heading)
        sheet.write('B1', 'Name', heading)
        sheet.write('C1', 'BPartner Group', heading)
        sheet.write('D1', 'Customer', heading)
        sheet.write('E1', 'Vendor', heading)
        sheet.write('F1', 'Sales Rep', heading)
        sheet.write('G1', 'Price List', heading)
        sheet.write('H1', 'Payment Rule', heading)
        sheet.write('I1', 'Payment Term', heading)
        sheet.write('J1', 'Flat Discount', heading)
        sheet.write('K1', 'Credit Status', heading)
        sheet.write('L1', 'Credit Limit', heading)
        sheet.write('M1', 'Credit Used', heading)
        sheet.write('N1', 'Open Balance', heading)
        sheet.write('O1', 'Active', heading)
        sheet.write('P1', 'Created', heading)
        row = 0
        col = 0
        if self.partner_ids:
            for partner in self.partner_ids:
                query = """SELECT rp.active FROM res_partner AS rp WHERE rp.id= %d""" % partner
                self.env.cr.execute(query)
                partner_active_status = self.env.cr.dictfetchall()
                credit_status = ""
                if partner.internal_name:
                    sheet.write(row + 1, col, partner.internal_name, align)
                else:
                    sheet.write(row + 1, col, "", align)

                sheet.write(row + 1, col + 1, partner.name, align)

                if partner.business_group_id.name:
                    sheet.write(row + 1, col + 2, partner.business_group_id.name, align)
                else:
                    sheet.write(row + 1, col + 2, "", align)
                if partner.customer_rank:
                    sheet.write(row + 1, col + 3, "Yes", align)
                else:
                    sheet.write(row + 1, col + 3, "No", align)
                if partner.supplier_rank:
                    sheet.write(row + 1, col + 4, "Yes", align)
                else:
                    sheet.write(row + 1, col + 4, "No", align)
                if partner.partner_status:
                    credit_status = \
                        dict(partner.fields_get(allfields=['partner_status'])['partner_status']['selection'])[
                            partner.partner_status]
                if partner.user_id.name:
                    sheet.write(row + 1, col + 5, partner.user_id.name, align)
                else:
                    sheet.write(row + 1, col + 5, "", align)
                open_balance = partner.credit_limit - partner.credit
                sheet.write(row + 1, col + 6, partner.property_product_pricelist.name, align)
                if partner.property_payment_term_id.name:  # Need To add Payment Rule
                    sheet.write(row + 1, col + 7, partner.property_payment_term_id.name, align)
                else:
                    sheet.write(row + 1, col + 7, "", align)
                if partner.property_payment_term_id.name:
                    sheet.write(row + 1, col + 8, partner.property_payment_term_id.name, align)
                else:
                    sheet.write(row + 1, col + 8, "", align)
                sheet.write(row + 1, col + 9, "", align)  # Need to add Flat Discount
                sheet.write(row + 1, col + 10, credit_status, align)
                sheet.write(row + 1, col + 11, partner.credit_limit, align)
                if partner.credit >= 0:
                    sheet.write(row + 1, col + 12, partner.credit, align)
                else:
                    sheet.write(row + 1, col + 12, partner.credit, neg_align)

                if open_balance >= 0:
                    sheet.write(row + 1, col + 13, open_balance, align)

                else:
                    sheet.write(row + 1, col + 13, open_balance, neg_align)
                if partner_active_status[0]["active"]:
                    sheet.write(row + 1, col + 14, "Yes", align)
                else:
                    sheet.write(row + 1, col + 14, "No", align)

                sheet.write(row + 1, col + 15, partner.create_date.strftime('%d/%m/%Y'), align)

                row += 1
        else:
            partner_id = self.env['res.partner'].search(
                [('active', 'in', [True, False]), ('company_id', 'in', [False, self.company_id.id])])
            for partner in partner_id:
                query = """SELECT rp.active FROM res_partner AS rp WHERE rp.id= %d""" % partner
                self.env.cr.execute(query)
                partner_active_status = self.env.cr.dictfetchall()
                credit_status = ""

                if partner.internal_name:
                    sheet.write(row + 1, col, partner.internal_name, align)
                else:
                    sheet.write(row + 1, col, "", align)

                sheet.write(row + 1, col + 1, partner.name, align)

                if partner.business_group_id.name:
                    sheet.write(row + 1, col + 2, partner.business_group_id.name, align)
                else:
                    sheet.write(row + 1, col + 2, "", align)

                if partner.customer_rank:
                    sheet.write(row + 1, col + 3, "Yes", align)
                else:
                    sheet.write(row + 1, col + 3, "No", align)
                if partner.supplier_rank:
                    sheet.write(row + 1, col + 4, "Yes", align)
                else:
                    sheet.write(row + 1, col + 4, "No", align)

                if partner.partner_status:
                    credit_status = \
                        dict(partner.fields_get(allfields=['partner_status'])['partner_status']['selection'])[
                            partner.partner_status]
                if partner.user_id.name:
                    sheet.write(row + 1, col + 5, partner.user_id.name, align)
                else:
                    sheet.write(row + 1, col + 5, "", align)
                open_balance = partner.credit_limit - partner.credit
                sheet.write(row + 1, col + 6, partner.property_product_pricelist.name, align)
                if partner.property_payment_term_id.name:
                    sheet.write(row + 1, col + 7, partner.property_payment_term_id.name,
                                align)  # Need To add Payment Rule
                else:
                    sheet.write(row + 1, col + 7, "", align)

                if partner.property_payment_term_id.name:
                    sheet.write(row + 1, col + 8, partner.property_payment_term_id.name, align)
                else:
                    sheet.write(row + 1, col + 8, "", align)

                sheet.write(row + 1, col + 9, "", align)  # Need To add Flat Discount
                sheet.write(row + 1, col + 10, credit_status, align)
                sheet.write(row + 1, col + 11, partner.credit_limit, align)
                if partner.credit >= 0:
                    sheet.write(row + 1, col + 12, partner.credit, align)
                else:
                    sheet.write(row + 1, col + 12, partner.credit, neg_align)

                if open_balance >= 0:
                    sheet.write(row + 1, col + 13, open_balance, align)

                else:
                    sheet.write(row + 1, col + 13, open_balance, neg_align)

                if partner_active_status[0]["active"]:
                    sheet.write(row + 1, col + 14, "Yes", align)
                else:
                    sheet.write(row + 1, col + 14, "No", align)
                sheet.write(row + 1, col + 15, partner.create_date.strftime('%d/%m/%Y'), align)

                row += 1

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
        report_name = 'Customer Details'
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
