import io
from datetime import datetime

import xlsxwriter
from botocore.compat import total_seconds

from odoo import http, fields
from odoo.http import request
from odoo.tools import json


class EmployeeDashboardController(http.Controller):

    @http.route(['/portal/status/emp'], type='http', auth='user', website=True)
    def employee_status_dashboard(self, **kw):
        start_date = kw.get('start_date')
        end_date = kw.get('end_date')

        users = request.env['res.users'].sudo().search([])

        user_application_data = []
        for user in users:
            domain = [('engineer_id', '=', user.id)]
            if start_date:
                domain.append(('create_date', '>=', start_date))
            if end_date:
                domain.append(('create_date', '<=', end_date))

            app_count = request.env['sgs.application'].sudo().search_count(domain)
            comp_count = request.env['sgs.application'].sudo().search_count(
                domain + [('state', '=', 'completed')])

            user_application_data.append({
                'user': user,
                'app_count': app_count,
                'comp_count': comp_count,
                'chart_data': {
                    'labels': ['Completed Applications', 'Total Applications'],
                    'datasets': [{'backgroundColor': ['#EB5B00', '#FFF8F3'], 'data': [comp_count, app_count]}]
                }
            })

        return request.render('kg_sgs_application.emp_dashboard_template', {
            'user_application_data': user_application_data,
            'start_date': start_date,
            'end_date': end_date,
        })

    @http.route(['/portal/appli/status'], type='http', auth='user', website=True, csrf=False)
    def employee_application_status(self, **kw):
        Application = request.env['sgs.application']
        states = ['draft', 'assigned', 'send_back', 'action_done', 'wait', 'sent_sce', 'payment_done', 'pending',
                  'completed', 'rejected']

        start_date = kw.get('start_date')
        end_date = kw.get('end_date')

        state_counts = {state: 0 for state in states}

        domain = []
        if start_date and end_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            domain = [('create_date', '>=', start_date), ('create_date', '<=', end_date)]

        for state in states:
            count = Application.search([('state', '=', state)])
            if start_date and end_date:
                if isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d')
                if isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d')
                count = count.filtered(
                    lambda x: x.create_date.date() >= start_date.date() and x.create_date.date() <= end_date.date())
            state_counts[state] = len(count)

        return request.render('kg_sgs_application.emp_appli_status_template', {
            'state_counts': state_counts,
        })

    @http.route(['/portal/status/section'], type='http', auth='user', website=True)
    def employee_section_status(self, **kw):
        start_date = kw.get('start_date')
        end_date = kw.get('end_date')

        domain = []
        if start_date:
            domain.append(('create_date', '>=', start_date))
        if end_date:
            domain.append(('create_date', '<=', end_date))

        appli_search = request.env['sgs.section'].sudo().search([])
        sections = []

        sections_sgs = request.env['sgs.application'].sudo().search(
            [('state', 'in', ['completed', 'pending'])] + domain
        )

        for rec in appli_search:
            section_completed_count = len(
                sections_sgs.filtered(lambda x: x.section_id == rec and x.state == 'completed'))
            section_pending_count = len(
                sections_sgs.filtered(lambda x: x.section_id == rec and x.state == 'pending'))

            sections.append({
                'rec': rec,
                'section_completed_count': section_completed_count,
                'section_pending_count': section_pending_count,
                'chart_doughnut': {
                    'labels': ['Completed Applications', 'Pending Applications'],
                    'datasets': [{'backgroundColor': ['#EB5B00', '#FFF8F3'],
                                  'data': [section_completed_count, section_pending_count]}]
                }
            })

        return request.render('kg_sgs_application.emp_section_template',
                              {'sections': sections, 'start_date': start_date, 'end_date': end_date})

    @http.route(['/portal/status/kpi'], type='http', auth='user', website=True)
    def employee_kpi_status(self, **kw):
        group_id = request.env.ref('kg_sgs_application.application_engineer_access').id
        users = request.env['res.users'].search([('groups_id', 'in', [group_id])])

        user_data = []
        total_seconds = 0
        for user in users:
            completed = request.env['sgs.application'].search(
                [ ('engineer_id', '=', user.id)])
            completed_count = request.env['sgs.application'].search_count(
                [ ('engineer_id', '=', user.id)])
            for rec in completed:
                elapsed_time = rec.elapsed_time
                if elapsed_time:
                    hours, minutes, seconds = map(int, elapsed_time.split(':'))

                    total_seconds += hours * 3600 + minutes * 60 + seconds

            total_hours = total_seconds / 3600
            total_hours = "{:.2f}".format(total_hours)
            division_result = 0
            try:
                total_hours_float = float(total_hours)
            except ValueError:
                print('Invalid total hours value. Please provide a valid number.')
            else:
                # Check conditions
                if total_hours_float == 0.00 and completed_count == 0:
                    print('hai')
                elif total_hours_float == 0:
                    print('Total hours cannot be zero, cannot perform division.')
                elif completed_count == 0:
                    print('Completed count is zero, result will be zero.')
                else:
                    # Perform the division
                    division_result = completed_count / total_hours_float
                    print('Division Result:', division_result)


            user_data.append({
                'name': user.name.strip(),
                'completed': division_result,
            })

        # Create a string representation of the user data without quotes for keys
        user_data_js = ', '.join(
            f'{{ name: "{user["name"]}", completed: {user["completed"]} }}' for user in user_data
        )
        user_data_js = f'[{user_data_js}]'  # Wrap it in brackets to form an array

        return request.render('kg_sgs_application.emp_kpi_template', {
            'user_data_json': user_data_js,  # Pass the JavaScript string to the template
        })


    @http.route(['/all/application'], type='http', auth='user', website=True)
    def all_applications(self, page=1, **kw):
        search_domain = []
        per_page = 10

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

        try:
            page = int(page)
        except ValueError:
            page = 1

        offset = (page - 1) * per_page

        all_appli = request.env['sgs.application'].sudo().search(search_domain, limit=per_page, offset=offset)

        group_id = request.env.ref('kg_sgs_application.application_engineer_access').id
        sce_users = request.env['res.users'].search([('groups_id','in',group_id)])


        total_applications = request.env['sgs.application'].sudo().search_count(search_domain)

        total_pages = (total_applications + per_page - 1) // per_page

        vals = {
            'all_appli': all_appli,
            'sce_users': sce_users,
            'search_values': kw,
            'page': page,
            'total_pages': total_pages,
        }

        return request.render('kg_sgs_application.portal_all_application', vals)

    @http.route('/download/excel', type='http', auth='user', website=True)
    def download_excel(self, **kw):
        search_domain = []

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

    @http.route('/update/engineer', type='json', auth='user', methods=['POST'])
    def update_engineer(self, application_id, engineer_id):
        try:
            application = request.env['sgs.application'].browse(int(application_id))

            if application.exists():
                application.engineer_id = int(engineer_id)
                application.state = 'assigned'

                mail_id = application.engineer_id.partner_id.email
                mail_values = {
                    'subject': 'Notification: Application {} Assigned to You'.format(application.name),
                    'body_html': '''
                                    <p>Dear {},</p>
                                    <p>We are pleased to inform you that the application {} has been assigned to you as the Conformity Engineer.</p>
                                    <p>Please review the details and take any necessary actions.</p>
                                    <p>Best regards,<br/>{}</p>
                                '''.format(application.engineer_id.name, application.name,request.env.company.name),

                    'email_to': mail_id,
                }


                request.env['mail.mail'].sudo().create(mail_values).send()
                timeline = request.env['application.timeline.event'].create({
                    'application_id': application.id,
                    'event_name': 'Application submitted  Conformity Engineer',
                    'event_date': fields.Datetime.now(),
                    'description': '{} submitted the application to {}.'.format(request.env.user.name, application.engineer_id.name),
                })
                application.write({
                    'timeline_event_ids': [(4, timeline.id)]
                })
                application.start_time = fields.Datetime.now()
                application.end_time = False  # Reset end time when restarting
                application.elapsed_time = "00:00:00"  # Reset elapsed time


                return {'success': True}
            else:
                return {'success': False, 'error': 'Application not found'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/update/payment_state', type='json', auth='user', methods=['POST'])
    def update_payment(self, application_id, payment_state):
        application = request.env['sgs.application'].browse(int(application_id))
        if application and payment_state:
            application.state = 'payment_done'
            application.payment = payment_state




