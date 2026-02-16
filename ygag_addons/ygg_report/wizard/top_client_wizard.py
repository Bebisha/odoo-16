import base64
import xlsxwriter
from odoo import models, api
from datetime import datetime
import re
from io import BytesIO
from odoo import models, fields
from odoo.exceptions import ValidationError


class TopClientWizard(models.TransientModel):
    _name = 'top.client.wizard'
    _description = ' Top Client Report Wizard'

    date_from = fields.Datetime(string="Start Date")
    date_to = fields.Datetime(string="End Date", default=fields.Date.context_today)
    # company_id = fields.Many2many('res.company',string="Company",default=lambda self: self.env.company)

    @api.onchange('date_from', 'date_to')
    def _onchange_date(self):
        if self.date_from and self.date_to:
            if self.date_from > self.date_to:
                raise ValidationError("Start Date cannot be greater than End Date.")

    def action_download_top_client_xls(self):
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Top 25 Clients By Sale')

        company_str = f'Company Name: {self.env.company.name}' if self.date_from else ''
        company_str_format = workbook.add_format(
            {'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        worksheet.merge_range('A1:G1', company_str, company_str_format)

        date_range_format = workbook.add_format({'bold': True, 'font_size': 10, 'align': 'center', 'valign': 'vcenter'})
        header_format = workbook.add_format(
            {'bold': True, 'border': 1, 'align': 'left', 'text_wrap': True, 'valign': 'vcenter', 'font_size': 10, })
        data_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'font_size': 10, })
        num_data_format = workbook.add_format({'align': 'right', 'num_format': '0.00', 'font_size': 10, })
        title_format = workbook.add_format({'bold': True, 'font_size': 12, 'align': 'center', 'valign': 'vcenter'})

        worksheet.merge_range('A2:G2', 'Top 25 Clients By Sale', title_format)

        if self.date_from:
            date_range_str = f'{self.date_from} to {self.date_to}'
        else:
            date_range_str = f'As On Date {self.date_to}'
        worksheet.merge_range('A3:G3', date_range_str, date_range_format)

        worksheet.write_row('A4', [''] * 14)
        worksheet.set_row(1,30)
        worksheet.set_row(4,25)

        column_widths = [15, 10, 30, 25, 15, 15, 15]
        for col, width in enumerate(column_widths):
            worksheet.set_column(col, col, width)

        headers = ['Parent Customer', 'Corporate id', 'Customer Name', 'Company',
                   'Foreign Currency', 'Amount in AED','Amount Foreign Currency']

        worksheet.write_row('A5', headers, header_format)

        legacy_domain = []
        if self.date_from:
            legacy_domain.append(('date_purchased', '>=', self.date_from))
        if self.date_to:
            legacy_domain.append(('date_purchased', '<=', self.date_to))
        # legacy_domain.append(('company_id', 'in', self.env.company.ids))

        domain = []
        if self.date_from:
            domain.append(('created_on', '>=', self.date_from))
        if self.date_to:
            domain.append(('created_on', '<=', self.date_to))
        # domain.append(('company_id', 'in', self.env.company.ids))

        ecom_domain = []
        if self.date_from:
            ecom_domain.append(('date_placed', '>=', self.date_from))
        if self.date_to:
            ecom_domain.append(('date_placed', '<=', self.date_to))
        # ecom_domain.append(('company_id', 'in', self.env.company.ids))

        white_domain = []
        if self.date_from:
            white_domain.append(('sold_on', '>=', self.date_from))
        if self.date_to:
            white_domain.append(('sold_on', '<=', self.date_to))
        # white_domain.append(('company_id', 'in', self.env.company.ids))

        group_domain = []
        if self.date_from:
            group_domain.append(('modified_on', '>=', self.date_from))
        if self.date_to:
            group_domain.append(('modified_on', '<=', self.date_to))
        # group_domain.append(('company_id', 'in', self.env.company.ids))


        customer_dict = {}
        legacy_dict = {}
        white_dict = {}
        ecom_dict = {}
        gift_order_dict = {}
        my_order_dict = {}
        gift_shop_dict = {}
        gift_order_line_dict = {}
        legacy_order_ids = self.env['ygg.legacy.order'].search(legacy_domain)
        white_order_ids = self.env['white.label.order'].search(white_domain)
        sale_order_ids = self.env['ygg.orders.order'].search(domain)
        ecom_orders_ids = self.env['ecom.orders'].search(ecom_domain)
        # ffff = ecom_orders_ids.mapped('partner_id')
        # nnnn = ecom_orders_ids.filtered(lambda l:l.amount  )
        gift_order_ids = self.env['group.gift.orders'].search(group_domain)
        my_order_ids = self.env['my.rewards.order'].search(group_domain)
        # gift_shop_order_ids = self.env['gift.shop.orders'].search(domain)
        # gift_shop_order_line_ids = self.env['gift.shop.order.line'].search(domain)
        #
        #
        # if sale_order_ids:
        #     for order in sale_order_ids:
        #         if order.customer_id not in customer_dict:
        #             customer_dict[order.customer_id] = 0
        #         customer_dict[order.customer_id] += order.amount
        #
        # if legacy_order_ids:
        #     for order in legacy_order_ids:
        #         if order.customer_id not in legacy_dict:
        #             legacy_dict[order.customer_id] = 0
        #         legacy_dict[order.customer_id] += order.total_amount
        #
        # if white_order_ids:
        #     for white in white_order_ids:
        #         if white.customer_id not in white_dict:
        #             white_dict[white.customer_id] = 0
        #         white_dict[white.customer_id] += white.amount_total
        #
        # if ecom_orders_ids:
        #     for order in ecom_orders_ids:
        #         for line in order.line_ids:
        #             if line.partner_id not in ecom_dict:
        #                 ecom_dict[line.partner_id]= 0
        #             ecom_dict[line.partner_id] += line.line_price_incl_tax
        #
        # if gift_order_ids:
        #     for order in gift_order_ids:
        #         if order.corporate_id not in gift_order_dict:
        #             gift_order_dict[order.corporate_id] = 0
        #         gift_order_dict[order.corporate_id] += order.amount
        #
        # if my_order_ids:
        #     for order in my_order_ids:
        #         if order.customer_id not in my_order_dict:
        #             my_order_dict[order.customer_id] = 0
        #         my_order_dict[order.customer_id] += order.amount
        #
        # if gift_shop_order_ids:
        #     for order in gift_order_ids:
        #         if order.corporate_id not in gift_shop_dict:
        #             gift_shop_dict[order.corporate_id] =0
        #         gift_shop_dict[order.corporate_id] += order.amount

        # if gift_shop_order_line_ids:
        #     for order in gift_shop_order_line_ids:
        #         if order.corporate_id not in gift_order_line_dict:
        #             gift_order_line_dict[order.corporate_id] =0
        #         gift_order_line_dict[order.corporate_id] += order.amount

        # Initialize the combined dictionary
        combined_dict = {}

        # Function to add or update entries in the combined dictionary
        def update_combined_dict(partner_id, amount):
            if not partner_id:
                return
            if partner_id.customer_rank >= 1:
                if partner_id not in combined_dict:
                    combined_dict[partner_id] = 0
                combined_dict[partner_id] += amount

        if sale_order_ids:
            for order in sale_order_ids:
                update_combined_dict(order.customer_id, order.amount)

        if legacy_order_ids:
            for order in legacy_order_ids:
                update_combined_dict(order.customer_id, order.total_amount)

        if white_order_ids:
            for order in white_order_ids:
                update_combined_dict(order.partner_id, order.amount_total)

        if ecom_orders_ids:
            for order in ecom_orders_ids:
                for line in order.line_ids:
                    update_combined_dict(line.partner_id, line.line_price_incl_tax)

        if gift_order_ids:
            for order in gift_order_ids:
                update_combined_dict(order.corporate_id, order.amount)

        if my_order_ids:
            for order in my_order_ids:
                update_combined_dict(order.customer_id, order.amount)

        # if gift_shop_order_ids:
        #     for order in gift_shop_order_ids:
        #         update_combined_dict(order.corporate_id, order.amount)
        #
        # if gift_shop_order_line_ids:
        #     for order in gift_shop_order_line_ids:
        #         update_combined_dict(order.corporate_id, order.amount)

        sorted_customers = sorted(
            combined_dict.items(), key=lambda x: x[1], reverse=True
        )

        top_customers = sorted_customers[:25]

        row = 5

        for customer, amount in top_customers:
            worksheet.write(row, 0, customer.parent_customer_id.name or '', data_format)  # Parent Customer
            worksheet.write(row, 1, customer.id or '', data_format)  # Corporate ID
            worksheet.write(row, 2, customer.name or '', data_format)  # Customer Name
            worksheet.write(row, 3, customer.company_id.name or '', data_format)  # Company
            worksheet.write(row, 4, customer.currency_id.name or '', data_format)  # Foreign Currency
            worksheet.write(row, 5, amount or 0.00, num_data_format)  # Amount AED
            worksheet.write(row, 6, amount / customer.currency_id.rate if customer.currency_id.rate else 0.00,
                            num_data_format)  # Amount in Foreign Currency
            row += 1
        workbook.close()
        output.seek(0)
        file_data = base64.b64encode(output.read())
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': f'Top 25 Clients By Sale.xlsx',
            'type': 'binary',
            'datas': file_data,
            'res_model': 'paid.customer.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
