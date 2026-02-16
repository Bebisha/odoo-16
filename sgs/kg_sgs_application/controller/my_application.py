import io
from datetime import datetime

import xlsxwriter

from odoo import http
from odoo.http import request
from odoo.tools import json


class MyApplicationController(http.Controller):

    @http.route(['/my/application'], type='http', auth='user', website=True, methods=['POST', 'GET'],)
    def my_applications(self, **kw):

        search_domain = [('engineer_id', '=', request.env.uid),('company_id', '=', request.env.user.company_id.id)]

        if kw.get('search_field') and (kw.get('search_value') or (kw.get('start_date') and kw.get('end_date'))):
            field_map = {
                'reference': 'name',
                'company': 'partner_id.name',
                'sub_category': 'sub_category_id.name',
                'regulation': 'regulation_id.name',
                'section': 'section_id.name',
                # 'client_name': 'partner_id.name',
                'issue_date': 'issue_date',
                'expiry_date': 'expiry_date',
                'created_date': 'create_date',
            }

            search_field = kw.get('search_field')
            search_value = kw.get('search_value')

            if search_field in ['issue_date', 'expiry_date', 'created_date']:
                # Map the field names for the database search
                field_name = field_map.get(search_field)

                if kw.get('start_date') and kw.get('end_date'):
                    start_date = kw['start_date']
                    end_date = kw['end_date']
                    search_domain.append((field_name, '>=', start_date))
                    search_domain.append((field_name, '<=', end_date))
            else:
                search_domain.append((field_map[search_field], 'ilike', search_value))

        if kw.get('state'):
            search_domain.append(('state', '=', kw.get('state')))

        page = int(kw.get('page', 1))
        limit = 20
        offset = (page - 1) * limit

        total_count = request.env['sgs.application'].sudo().search_count(search_domain)
        total_pages = (total_count + limit - 1) // limit

        my_appli = request.env['sgs.application'].sudo().search(search_domain, limit=limit, offset=offset,order='create_date desc')
        group_id = request.env.ref('kg_sgs_application.application_engineer_access').id
        senior_group_id = request.env.ref('kg_sgs_application.application_senior_engineer_access').id
        sce_users = request.env['res.users'].search([('groups_id', 'in', group_id),('groups_id', 'in', senior_group_id)])

        vals = {
            'my_appli': my_appli,
            'search_values': kw,
            'page': page,
            'total_pages': total_pages,
            'sce_users':sce_users,
        }

        return request.render('kg_sgs_application.portal_my_application', vals)

    @http.route('/my/download/excel', type='http', auth='user', website=True)
    @http.route('/download/excel/form', type='http', auth='user', website=True)
    def my_download_excel(self, **kw):
        search_domain = [('engineer_id', '=', request.env.uid)]

        if kw.get('search_field') and kw.get('search_value'):
            field_map = {
                'reference': 'name',
                'company': 'partner_id.name',
                'client_name': 'partner_id.name',
            }

            search_field = kw.get('search_field')
            search_value = kw.get('search_value')

            if search_field in ['issue_date', 'expiry_date', 'created_date']:
                search_domain.append((field_map[search_field], '=', search_value))
            else:
                search_domain.append((field_map[search_field], 'ilike', search_value))

        if kw.get('state'):
            search_domain.append(('state', '=', kw.get('state')))

        applications = request.env['sgs.application'].sudo().search(search_domain)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Applications')

        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#F7F7F7',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        cell_format = workbook.add_format({
            'text_wrap': True,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        worksheet.set_column('A:A', 15)
        worksheet.set_column('B:B', 30)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:E', 20)
        worksheet.set_column('F:F', 25)
        worksheet.set_column('G:G', 20)
        worksheet.set_column('H:H', 25)
        worksheet.set_column('I:I', 20)
        worksheet.set_column('J:J', 20)
        worksheet.set_column('K:K', 20)
        worksheet.set_column('L:L', 20)
        worksheet.set_column('M:M', 20)
        worksheet.set_column('N:N', 20)
        worksheet.set_column('O:O', 20)
        worksheet.set_column('P:P', 20)
        worksheet.set_column('Q:Q', 20)
        worksheet.set_column('R:R', 20)
        worksheet.set_column('T:T', 20)
        worksheet.set_column('U:U', 20)
        worksheet.set_column('V:V', 20)
        worksheet.set_column('W:W', 20)
        worksheet.set_column('X:X', 20)

        headers = [
            'Reference', 'Company', 'Service Type', 'Sections', 'Product Category', 'Sub Category',
            'Payment', 'Conformity Engineer', 'Certificate Ref', 'Certificate No', 'Issue Date', 'Expiry Date',
            'Tax Invoice', 'SL No', 'Product Name', 'Brand', 'Model No.', 'Test Report Date', 'Test Report', 'Factory',
            'Dimension/Size', 'Barcode', 'Country', 'Standard'
        ]

        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)

        date_format = workbook.add_format({'num_format': 'yyyy-mm-dd', 'border': 1})

        row = 1
        for application in applications:
            worksheet.write(row, 0, application.name or '', cell_format)
            worksheet.write(row, 1, application.partner_id.name or '', cell_format)
            worksheet.write(row, 2, application.service_type or '', cell_format)
            worksheet.write(row, 3, application.section_id.name or '', cell_format)
            worksheet.write(row, 4, application.product_category_id.name or '', cell_format)
            worksheet.write(row, 5, application.sub_category_id.name or '', cell_format)

            payment_display_name = dict(application._fields['payment'].selection).get(application.payment, '')
            worksheet.write(row, 6, payment_display_name or '', cell_format)

            worksheet.write(row, 7, application.engineer_id.name or '', cell_format)
            worksheet.write(row, 8, application.certificate_id.name or '', cell_format)
            worksheet.write(row, 9, application.certificate_no or '', cell_format)
            worksheet.write(row, 10, application.issue_date or '', date_format)
            worksheet.write(row, 11, application.expiry_date or '', date_format)
            worksheet.write(row, 12, application.tax_invoice or '', cell_format)

            # Loop through products
            for product in application.product_ids:
                worksheet.write(row, 13, product.sl_no or '', cell_format)
                worksheet.write(row, 14, product.name or '', cell_format)
                worksheet.write(row, 15, product.brand_name or '', cell_format)
                worksheet.write(row, 16, product.model_no or '', cell_format)

                test_report_date = product.test_report_date
                if test_report_date:
                    worksheet.write_datetime(row, 17, test_report_date, date_format)
                else:
                    worksheet.write(row, 17, '', cell_format)

                worksheet.write(row, 18, product.test_report or '', cell_format)
                worksheet.write(row, 19, product.factory or '', cell_format)
                worksheet.write(row, 20, product.dimension_size or '', cell_format)
                worksheet.write(row, 21, product.barcode or '', cell_format)
                worksheet.write(row, 22, product.country_id.name if product.country_id else '', cell_format)
                worksheet.write(row, 23, product.standard_name if product.standard_name else '', cell_format)

                row += 1

        workbook.close()

        output.seek(0)
        response = request.make_response(output.read(),
                                         headers=[
                                             ('Content-Disposition', 'attachment; filename=Application.xlsx'),
                                             ('Content-Type',
                                              'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                                         ])
        return response
