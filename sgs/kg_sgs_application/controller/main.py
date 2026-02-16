import io
from datetime import datetime

import pytz
import xlsxwriter
from werkzeug.utils import redirect

from odoo import http, fields
from odoo.http import request
from odoo.tools import json


class EmployeeDashboardController(http.Controller):

    @http.route(['/portal/status/emp'], type='http', auth='user', website=True)
    def employee_status_dashboard(self, **kw):
        start_date = kw.get('start_date')
        end_date = kw.get('end_date')
        current_user = request.env.user

        # Check if user is in portal group
        is_portal_user = current_user.has_group('base.group_portal') and not current_user.has_group('base.group_user')

        # Show only current user if portal user, else show all company users
        if is_portal_user:
            users = request.env['res.users'].sudo().browse([current_user.id])
        else:
            users = request.env['res.users'].sudo().search([('company_id', '=', current_user.company_id.id)])

        user_application_data = []
        for user in users:
            domain = [('engineer_id', '=', user.id), ('company_id', '=', current_user.company_id.id)]
            if start_date:
                domain.append(('create_date', '>=', start_date))
            if end_date:
                domain.append(('create_date', '<=', end_date))

            app_count = request.env['sgs.application'].sudo().search_count(domain)
            comp_count = request.env['sgs.application'].sudo().search_count(domain + [('state', '=', 'completed')])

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

        domain = [('company_id', '=', request.env.user.company_id.id)]

        if request.env.user.has_group('base.group_portal'):
            domain += [('user_id', '=', request.env.user.id)]

        if start_date and end_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            domain += [('create_date', '>=', start_date), ('create_date', '<=', end_date)]

        for state in states:
            count = Application.search(domain + [('state', '=', state)])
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

        appli_search = request.env['sgs.section'].sudo().search([('company_id', '=', request.env.user.company_id.id)])
        sections = []

        sections_sgs = request.env['sgs.application'].sudo().search(
            [('state', 'in', ['completed', 'pending']), ('company_id', '=', request.env.user.company_id.id)] + domain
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
        current_user = request.env.user

        if current_user.has_group('base.group_portal'):
            users = request.env['res.users'].browse(current_user.id)
        else:
            users = request.env['res.users'].search([('groups_id', 'in', [group_id])])

        user_data = []

        for user in users:
            completed = request.env['sgs.application'].search([('engineer_id', '=', user.id)])
            completed_count = len(completed)

            total_seconds = 0
            for rec in completed:
                elapsed_time = rec.elapsed_time
                if elapsed_time:
                    try:
                        hours, minutes, seconds = map(int, elapsed_time.split(':'))
                        total_seconds += hours * 3600 + minutes * 60 + seconds
                    except Exception:
                        continue  # Skip if format is invalid

            total_hours = total_seconds / 3600 if total_seconds else 0.0
            total_hours_formatted = "{:.2f}".format(total_hours)

            division_result = 0
            try:
                total_hours_float = float(total_hours_formatted)
                if total_hours_float and completed_count:
                    division_result = completed_count / total_hours_float
            except ValueError:
                pass

            user_data.append({
                'name': user.name.strip(),
                'completed': round(division_result, 2),
            })

        user_data_js = ', '.join(
            f'{{ name: "{user["name"]}", completed: {user["completed"]} }}' for user in user_data
        )
        user_data_js = f'[{user_data_js}]'

        return request.render('kg_sgs_application.emp_kpi_template', {
            'user_data_json': user_data_js,
        })

    @http.route(['/all/application'], type='http', auth='user', website=True)
    def all_applications(self, page=1, **kw):

        group_id = request.env.ref('kg_sgs_application.application_senior_engineer_access').id
        if not request.env.user.has_group('kg_sgs_application.application_senior_engineer_access'):
            return redirect('/')
        search_domain = [('company_id', '=', request.env.user.company_id.id),('product_category_id', 'in', request.env.user.product_category_ids.ids)]
        per_page = 20

        if kw.get('search_field') and (kw.get('search_value') or (kw.get('start_date') and kw.get('end_date'))):
            field_map = {
                'reference': 'name',
                'company': 'partner_id.name',
                'regulation': 'regulation_id.name',
                'section': 'section_id.name',
                'sub_category': 'sub_category_id.name',

                # 'client_name': 'partner_id.name',
                'issue_date': 'issue_date',
                'expiry_date': 'expiry_date',
                'created_date': 'create_date',
            }

            search_field = kw.get('search_field')
            search_value = kw.get('search_value')

            if search_field in ['issue_date', 'expiry_date', 'created_date']:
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

        try:
            page = int(page)
        except ValueError:
            page = 1

        offset = (page - 1) * per_page

        all_appli = request.env['sgs.application'].sudo().search(search_domain, limit=per_page, offset=offset,
                                                                 order='create_date desc')

        # group_id = request.env.ref('kg_sgs_application.application_engineer_access').id
        # sce_users = request.env['res.users'].search([('groups_id','in',group_id)])
        sce_users = request.env['res.users'].sudo().search([('kg_engineer', '!=', False)])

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
        import io
        import xlsxwriter
        from odoo import http
        from odoo.http import request

        search_domain = []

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

        worksheet.set_column('A:A', 15)  # Reference
        worksheet.set_column('B:B', 30)  # Company
        worksheet.set_column('C:C', 15)  # Service Type
        worksheet.set_column('D:D', 15)  # Sections
        worksheet.set_column('E:E', 20)  # Product Category
        worksheet.set_column('F:F', 25)  # Sub Category
        worksheet.set_column('G:G', 20)  # Payment
        worksheet.set_column('H:H', 25)  # Conformity Engineer
        worksheet.set_column('I:I', 20)  # Certificate Ref
        worksheet.set_column('J:J', 20)  # Certificate No
        worksheet.set_column('K:K', 20)  # Issue Date
        worksheet.set_column('L:L', 20)  # Expiry Date
        worksheet.set_column('M:M', 20)  # Tax Invoice
        worksheet.set_column('N:N', 20)  # SL No
        worksheet.set_column('O:O', 20)  # Product Name
        worksheet.set_column('P:P', 20)  # Brand
        worksheet.set_column('Q:Q', 20)  # Model No.
        worksheet.set_column('R:R', 20)  # Test Report Date
        worksheet.set_column('S:S', 20)  # Test Report
        worksheet.set_column('T:T', 20)  # Factory
        worksheet.set_column('U:U', 20)  # Dimension/Size
        worksheet.set_column('V:V', 20)  # Barcode
        worksheet.set_column('W:W', 20)  # Country
        worksheet.set_column('X:X', 20)  # Standard

        # **Updated Headers (Removed "Customers")**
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

                worksheet.write(row, 18, product.test_report or '', cell_format)  # Test Report
                worksheet.write(row, 19, product.factory or '', cell_format)  # Factory
                worksheet.write(row, 20, product.dimension_size or '', cell_format)  # Dimension/Size
                worksheet.write(row, 21, product.barcode or '', cell_format)  # Barcode
                worksheet.write(row, 22, product.country_id.name if product.country_id else '', cell_format)  # Country
                worksheet.write(row, 23, product.standard_name if product.standard_name else '',
                                cell_format)  # Standard

                row += 1  # Move to the next row only within product loop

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
            # Get the application record using the provided application_id
            application = request.env['sgs.application'].browse(int(application_id))

            # Check if the application exists
            if not application.exists():
                return {'success': False, 'error': 'Application not found'}

            # Get the batch_id of the application
            batch_id = application.batch_id

            if batch_id:
                # If batch_id exists, find all applications with the same batch_id
                batch_applications = request.env['sgs.application'].search([('batch_id', '=', batch_id)])
            else:
                # If no batch_id exists, update only the current application
                batch_applications = application

            if not batch_applications:
                return {'success': False, 'error': 'No applications found to update'}

            for app in batch_applications:
                app.engineer_id = int(engineer_id)
                app.state = 'assigned'

                # Send email notification to the engineer
                mail_id = app.engineer_id.partner_id.email
                mail_values = {
                    'subject': f'Notification: Application {app.name} Assigned to You',
                    'body_html': f'''
                        <p>Dear {app.engineer_id.name},</p>
                        <p>We are pleased to inform you that the application {app.name} has been assigned to you as the Conformity Engineer.</p>
                        <p>Please review the details and take any necessary actions.</p>
                        <p>Best regards,<br/>{request.env.company.name}</p>
                    ''',
                    'email_to': mail_id,
                }
                request.env['mail.mail'].sudo().create(mail_values).send()

                # Create a timeline event for the application
                user = request.env.user
                user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
                current_time_utc = fields.Datetime.now()
                localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
                formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')

                timeline = request.env['application.timeline.event'].create({
                    'application_id': app.id,
                    'event_name': 'Application submitted to conformity engineer',
                    'event_date': formatted_time,
                    'description': f'{user.name} submitted the application to {app.engineer_id.name}.',
                })
                app.write({
                    'timeline_event_ids': [(4, timeline.id)]
                })

                # Update the application's start time
                app.start_time = fields.Datetime.now()
                app.end_time = False
                app.elapsed_time = "00:00:00"

            return {'success': True}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/update/payment_state', type='json', auth='user', methods=['POST'])
    def update_payment(self, application_id, payment_state):
        application = request.env['sgs.application'].browse(int(application_id))
        if application and payment_state:
            application.state = 'payment_done'
            application.payment = payment_state

    @http.route('/unlink_product', type='json', auth='user', methods=['POST'])
    def unlink_product(self, **kwargs):

        application_id = kwargs.get('application_id')

        product_id = kwargs.get('product_id')

        application = request.env['sgs.application'].browse(int(application_id))
        user = request.env.user

        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')

        current_time_utc = fields.Datetime.now()

        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)

        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')

        if application.exists():
            user = request.env.user

            user_tz = pytz.timezone(user.partner_id.tz or 'UTC')

            current_time_utc = fields.Datetime.now()

            localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)

            formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')

            product = request.env['sgs.product'].browse(int(product_id))

            linked_product = application.product_ids.filtered(lambda p: p.id == product.id)

            if linked_product:
                linked_product[0].unlink()
                timeline = request.env['application.timeline.event'].sudo().create({
                    'application_id': application.id,
                    'event_name': 'Product is Deleted',
                    'event_date': formatted_time,
                    'description': f"A Product is deleted by {request.env.user.name}",
                })
                application.sudo().write({
                    'timeline_event_ids': [(4, timeline.id)]
                })

                return {'status': 'success'}

        return {'status': 'error'}

    @http.route('/create_timeline_event', type='json', auth='user')
    def create_timeline_event(self, application_ids, state, reason):
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')

        for application_id in application_ids:
            application = request.env['sgs.application'].sudo().browse(application_id)

            if not application.exists():
                continue  # Skip non-existing applications

            # Event details based on state
            if state == 'sent_sce':
                event_name = 'Application Approved'
                description = f"The application was approved by {user.name} with reason: {reason}"
            elif state == 'rejected':
                event_name = 'Application Rejected'
                description = f"The application was rejected by {user.name} with reason: {reason}"
            else:
                event_name = 'Application Updated'
                description = f"The application state was updated by {user.name} to {state}"

            # Create the timeline event
            timeline_event = request.env['application.timeline.event'].sudo().create({
                'application_id': application.id,
                'event_name': event_name,
                'event_date': formatted_time,
                'description': description,
            })

            # Add the event to the application's timeline
            application.sudo().write({
                'timeline_event_ids': [(4, timeline_event.id)]
            })

        return {'success': True, 'message': 'Timeline event created successfully'}

    @http.route('/get/batch-id', type='json', auth='user', methods=['POST'])
    def get_batch_id(self, application_id):
        try:
            application = request.env['sgs.application'].browse(int(application_id))
            if not application.exists():
                return {'success': False, 'error': 'Application not found'}

            # Get the batch_id for this application
            batch_id = application.batch_id if application.batch_id else None

            return {'success': True, 'batch_id': batch_id}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/get/all-applications', type='json', auth='user', methods=['POST'])
    def get_all_applications(self):

        try:
            # Fetch all applications and prepare the batch dictionary
            applications = request.env['sgs.application'].sudo().search([])  # Adjust your model here
            batch_dict = {}

            # Iterate over applications and collect batch_id with corresponding application_ids
            for app in applications:
                batch_id = app.batch_id if app.batch_id else None
                if batch_id:
                    if batch_id not in batch_dict:
                        batch_dict[batch_id] = []
                    batch_dict[batch_id].append(app.id)

            return {'success': True, 'batch_dict': batch_dict}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/clear_product_ids', type='json', auth='user')
    def clear_product_ids(self, application_id):

        application = request.env['sgs.application'].sudo().browse(int(application_id))

        if application.exists():
            application.write({'product_ids': [(5, 0, application.product_ids.ids)]})  # 5 = unlink action in One2many
            return {'status': 'success'}
        else:
            return {'status': 'error', 'message': 'Application not found'}
