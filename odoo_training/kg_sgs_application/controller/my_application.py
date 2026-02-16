import io
from datetime import datetime

import xlsxwriter

from odoo import http
from odoo.http import request
from odoo.tools import json


class MyApplicationController(http.Controller):

    @http.route(['/my/application'], type='http', auth='user', website=True)
    def my_applications(self, **kw):
        search_domain = [('senior_engineer_id', '=', request.env.uid)]

        if kw.get('search_field') and kw.get('search_value'):
            field_map = {
                'reference': 'name',
                'company': 'partner_id.name',
                'client_name': 'partner_id.name',
                'issue_date': 'issue_date',
                'expiry_date': 'expiry_date',
                'created_date': 'create_date',
            }

            search_field = kw.get('search_field')
            search_value = kw.get('search_value')

            if search_field in ['issue_date', 'expiry_date', 'created_date']:
                search_domain.append((field_map[search_field], '=', search_value))
            else:
                search_domain.append((field_map[search_field], 'ilike', search_value))

        if kw.get('state'):
            search_domain.append(('state', '=', kw.get('state')))

        page = int(kw.get('page', 1))
        limit = 10
        offset = (page - 1) * limit

        total_count = request.env['sgs.application'].sudo().search_count(search_domain)
        total_pages = (total_count + limit - 1) // limit

        my_appli = request.env['sgs.application'].sudo().search(search_domain, limit=limit, offset=offset)
        group_id = request.env.ref('kg_sgs_application.application_engineer_access').id
        sce_users = request.env['res.users'].search([('groups_id', 'in', group_id)])

        vals = {
            'my_appli': my_appli,
            'search_values': kw,
            'page': page,
            'total_pages': total_pages,
            'sce_users':sce_users,
        }

        return request.render('kg_sgs_application.portal_my_application', vals)

    @http.route('/my/download/excel', type='http', auth='user', website=True)
    def my_download_excel(self, **kw):
        search_domain = [('senior_engineer_id', '=', request.env.uid)]

        if kw.get('search_field') and kw.get('search_value'):
            field_map = {
                'reference': 'name',
                'company': 'partner_id.name',
                'client_name': 'partner_id.name',
                # 'issue_date': 'issue_date',
                # 'expiry_date': 'expiry_date',
                # 'created_date': 'create_date',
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
        worksheet.set_column('C:C', 30)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:E', 15)
        worksheet.set_column('F:F', 20)

        headers = ['Reference', 'Company', 'Client Name', 'State']
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)

        row = 2
        for application in applications:
            worksheet.write(row, 0, application.name or '', cell_format)
            worksheet.write(row, 1, application.partner_id.name or '', cell_format)
            worksheet.write(row, 2, application.partner_id.name or '', cell_format)
            worksheet.write(row, 3, application.state or '', cell_format)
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