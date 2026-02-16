# -*- coding: utf-8 -*-
import base64
import io
import pytz
import logging
_logger = logging.getLogger(__name__)
import xlsxwriter
from datetime import timedelta, datetime
from odoo.http import request, Controller
from odoo import http, fields,_
import re


class WebFormController(Controller):
    def _prepare_home_portal_values(self, counters):
        """This function super the method and set count as none
        :param int counters: count of the product
        :param auth: The user must be authenticated and the current
        request will perform using the rights that the user was given.
        :param string type: HTTP Request and JSON Request,utilizing HTTP
        requests via the GET and POST methods. HTTP methods such as GET, POST,
        PUT, DELETE
        :return: values in counters
       """
        values = super()._prepare_home_portal_values(counters)
        if 's_count' in counters:
            values['s_count'] = None
        return values


_logger = logging.getLogger(__name__)


class BookingController(http.Controller):

    @http.route('/booking/form', type='http', auth='user', website=True)
    def booking_form(self, **kwargs):
        appli_id = kwargs.get('application_id')
        sequence = request.env['ir.sequence'].sudo().search([('code','=','sgs.portal.app')])
        prefix = sequence.prefix or ''
        number_next_actual = sequence.number_next_actual
        padding = sequence.padding or 0
        padded_number = str(number_next_actual).zfill(padding)
        final_sequence = f"{prefix}{padded_number}"
        application = request.env['sgs.application'].sudo().search([('id', '=', appli_id)],
                                                                   limit=1) if appli_id else None
        partners = request.env['res.partner'].sudo().search([
            ('is_company', '=', True),
            ('company_id', '=', request.env.user.company_id.id)
        ])
        user = request.env.user
        user_product_categories = user.sudo().product_category_ids

        sequence = final_sequence
        prod_category = request.env['sgs.product.category'].sudo().search([
            ('company_id', '=', request.env.user.company_id.id),
            ('id', 'in', user_product_categories.ids)
        ])
        print(prod_category,"prod_category")
        sub_category = request.env['sgs.sub.category'].sudo().search([('company_id','=',request.env.user.company_id.id)])
        section = request.env['sgs.section'].sudo().search([('company_id','=',request.env.user.company_id.id)])
        regulations = request.env['sgs.regulation'].sudo().search([('company_id','=',request.env.user.company_id.id)])
        users = request.env['res.users'].sudo().search([])
        group_id = request.env.ref('kg_sgs_application.application_senior_engineer_access').id
        sce_users = request.env['res.users'].sudo().search([('kg_engineer', '=', 'senior_ce')])
        products = request.env['sgs.product'].sudo().search([])
        templates = request.env['sgs.evaluation'].sudo().search([])
        countries = request.env['res.country'].sudo().search([])
        standard_id = request.env['sgs.standard'].sudo().search([])
        applications = []
        if application:
            domain = [('partner_id', '=', application.partner_id.id)]
            if application.engineer_id:
                domain.append(('engineer_id', '=', application.engineer_id.id))
            product_brands_and_models = [
                (product.brand_name, product.model_no)
                for product in application.product_ids
            ]
            regulations = request.env['sgs.regulation'].sudo().search([('section_id','=',application.section_id.id)])
            prod_category = request.env['sgs.product.category'].sudo().search(
                [('regulation_id','=',application.regulation_id.id)])
            sub_category = request.env['sgs.sub.category'].sudo().search(
                [('category_id','=',application.product_category_id.id)])
            matching_product_ids = []
            if product_brands_and_models:
                for brand_name, model_no in product_brands_and_models:
                    products = request.env['sgs.product'].sudo().search([
                        ('brand_name', '=', brand_name),
                        ('model_no', '=', model_no)
                    ])
                    matching_product_ids.extend(products.ids)
            if matching_product_ids:
                domain.append(('product_ids', 'in', matching_product_ids))
            domain.append(('id', '!=', application.id))
            applications = request.env['sgs.application'].sudo().search(domain, limit=3, order='create_date desc')
        portal_user = request.env.user
        portal_group = request.env.ref('base.group_user')
        is_portal_user = portal_group in portal_user.groups_id
        values = {
            'partners': partners,
            'prod_categories': prod_category,
            'sub_categories': sub_category,
            'sections': section,
            'regulations': regulations,
            'products': products,
            'users': users,
            'sce_users': sce_users,
            'sequence': 'new',
            'templates':templates,
            'application': application,
            'public_user':is_portal_user,
            'countries':countries,
            'standard_id':standard_id,
            'applications':applications,
        }
        return request.render('kg_sgs_application.web_form_template', values)

    @http.route('/booking/create_partner', type='json', auth='public', website=True)
    def create_partner(self, **kwargs):
        name = kwargs.get('name')
        phone = kwargs.get('phone')
        email = kwargs.get('email')
        tradelicence_validity = kwargs.get('tradelicence_validity')
        tradelicence_no = kwargs.get('tradelicence_no')
        child_records = kwargs.get('child_records', [])
        try:
            partner = request.env['res.partner'].sudo().create({
                'name': name,
                'phone': phone,
                'email': email,
                'trade_validity':tradelicence_validity,
                'trade_validity_no':tradelicence_no,
                'is_company': True,
                'company_id':request.env.user.company_id.id,
            })
            for child in child_records:
                child_name = child.get('name')
                child_phone = child.get('phone')
                child_email = child.get('email')
                if child_name or child_phone or child_email:
                    request.env['res.partner'].sudo().create({
                        'name': child_name,
                        'phone': child_phone,
                        'email': child_email,
                        'company_id': request.env.user.company_id.id,
                        'is_company': False,
                        'parent_id': partner.id,
                    })
            return {
                'success': True,
                'partner': {
                    'id': partner.id,
                    'name': partner.name
                }
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    @http.route('/application/submit/form', type='http', auth="user", website=True)
    def submit_form(self, **kwargs):
        attention_ids = request.httprequest.form.getlist('attention')
        attention_ids = [int(id) for id in attention_ids]
        application_id = kwargs.get('applications_id')
        partner = request.env['res.partner'].browse([int(kwargs.get('partner'))])
        section = request.env['sgs.section'].browse([int(kwargs.get('section'))])
        prod_category = request.env['sgs.product.category'].browse([int(kwargs.get('pro_cate'))])
        sub_category = request.env['sgs.sub.category'].browse([int(kwargs.get('sub_cate'))])
        regulation = request.env['sgs.regulation'].browse([int(kwargs.get('regulation'))])
        service_type = kwargs.get('service_type')
        sequence = request.env['ir.sequence'].sudo().next_by_code('sgs.portal.app')
        products = []
        i = 0
        while f'product_{i}' in kwargs:
            country_id = kwargs.get(f'country_id_{i}')
            if country_id == 'NaN':
                country_id = False
            test_report_date_str = kwargs.get(f'test_report_date_{i}')
            if test_report_date_str == 'null' or not test_report_date_str or test_report_date_str.strip() == '':
                test_report_date_str = None
            standard_ids_raw = request.httprequest.form.get(f'standard_ids_{i}')
            standard_names_raw = kwargs.get(f'standard_names_dis_{i}')
            standard_ids = []
            if standard_ids_raw:
                standard_ids = [int(s) for s in standard_ids_raw.split(',') if s.isdigit()]
            elif standard_names_raw:
                standard_names = [name.strip() for name in standard_names_raw.split(',') if name.strip()]
                for name in standard_names:
                    standard = request.env['sgs.standard'].sudo().search([('name', '=', name)], limit=1)
                    if not standard:
                        standard = request.env['sgs.standard'].sudo().create({'name': name})
                    standard_ids.append(standard.id)
            product_values = {
                'name': kwargs.get(f'product_{i}'),
                'brand_name': kwargs.get(f'brand_name_{i}'),
                'model_no': kwargs.get(f'model_no_{i}'),
                'test_report_date': test_report_date_str,
                'test_report': kwargs.get(f'test_report_{i}'),
                'factory': kwargs.get(f'factory_{i}'),
                'dimension_size': kwargs.get(f'dimension_size_{i}'),
                'barcode': kwargs.get(f'barcode_{i}'),
                'standard_name': kwargs.get(f'standard_names_{i}'),
                'country_id': int(country_id) if country_id and country_id.isdigit() else False,
                'standard_ids': [(6, 0, standard_ids)],
            }
            if not product_values['country_id']:
                product_values['country_name'] = kwargs.get(f'country_name_{i}')
            products.append((0, 0, product_values))
            i += 1
        print(application_id,"application_id")
        if application_id:
            attention_ids = request.httprequest.form.getlist('attention')
            print(attention_ids, "attention_ids")
            application = request.env['sgs.application'].sudo().browse(int(application_id))

            # ✅ FIX: ensure attention_ids_int is defined
            attention_ids_int = []
            if attention_ids:
                attention_ids_int = [int(s) for s in attention_ids if s.isdigit()]

            application.write({
                'attention_ids': [(6, 0, attention_ids_int)],
                'partner_id': partner.id if partner else application.partner_id.id,
                'section_id': section.id if section else application.section_id.id,
                'regulation_id': regulation.id if regulation else application.regulation_id.id,
                'service_type': service_type if service_type else application.service_type,
                'product_category_id': prod_category.id if prod_category else application.prod_category_id.id,
                'sub_category_id': sub_category.id if sub_category else application.sub_category_id.id,
            })
            products_to_add = []
            for product in products:
                product_data = product[2]
                filtered_product_data = {
                    key: value for key, value in product_data.items()
                    if value not in [None, '', False] or isinstance(value, (list, tuple))
                }
                for key, value in filtered_product_data.items():
                    if isinstance(value, str):
                        filtered_product_data[key] = value.strip()
                products_to_add.append((0, 0, filtered_product_data))
            if products_to_add:
                application.product_ids = [(5, 0, 0)] + products_to_add
                user = request.env.user
                user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
                current_time_utc = fields.Datetime.now()
                localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
                formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
                timeline = request.env['application.timeline.event'].sudo().create({
                    'application_id': application.id,
                    'event_name': 'Product Updated',
                    'event_date': formatted_time,
                    'description': f"The Product is updated by {request.env.user.name}",
                })
                application.sudo().write({
                    'timeline_event_ids': [(4, timeline.id)]
                })
            else:
                _logger.info(
                    "No new products were added. All provided products already exist in application.product_ids.")
        else:
            application = request.env['sgs.application'].sudo().create({
                'attention_ids': attention_ids,
                'partner_id': partner.id,
                'section_id': section.id,
                'regulation_id': regulation.id,
                'service_type': service_type,
                'product_category_id': prod_category.id,
                'sub_category_id': sub_category.id,
                'product_ids': products,
                'company_id': request.env.user.company_id.id,
            })
        return request.render('kg_sgs_application.thank_you_template', {
            'application_reference': application.name
        })

    @http.route('/application/readonly/submit/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def submit_readonly_form(self, **kwargs):
        application = request.env['sgs.application'].sudo().browse(int(kwargs.get('application')))
        file = request.httprequest.files.get('file-upload')
        pattern = r"<FileStorage: '([^']*)' \('([^']*)'\)>"
        match = re.search(pattern, str(file))
        application.start_time = fields.Datetime.now()
        application.end_time = False
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        portal_group = request.env.ref('base.group_portal')
        is_portal_user = portal_group in user.groups_id
        if match:
            filename = match.group(1)
            content_type = match.group(2)
            attachement = request.env['ir.attachment'].sudo().create({
                'name':filename,
                'datas':base64.b64encode(file.read()),
                'public': True,
                'mimetype':content_type
            })
            if file:
                application.write({
                    'attachment_ids': [(4,attachement.id)]
                })
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'Customer replied',
            'event_date': formatted_time,
            'description': "Customer replied To your mail",
        })
        application.sudo().write({
            'timeline_event_ids': [(4, timeline.id)]
        })
        return request.render('kg_sgs_application.thank_you_template')


    @http.route('/application/email/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def application_email_form(self, **kwargs):
        application = request.env['sgs.application'].sudo().browse(int(kwargs.get('application')))
        subject = kwargs.get('subject')
        email_to = kwargs.get('to')
        file = request.httprequest.files.get('attachment_mail')
        pattern = r"<FileStorage: '([^']*)' \('([^']*)'\)>"
        match = re.search(pattern, str(file))
        attachement = None
        if match:
            filename = match.group(1)
            content_type = match.group(2)

            attachement = request.env['ir.attachment'].sudo().create({
                'name': filename,
                'datas': base64.b64encode(file.read()),
                'public': True,
                'mimetype': content_type

            })
        plain_text = kwargs.get('content')

        if plain_text:
            # Style only <table> tags
            plain_text = re.sub(
                r'(<table\b[^>]*)(>)',
                r'\1 style="border-collapse: collapse; border: 1px solid black;" border="1"\2',
                plain_text
            )

            # Style only <td> and <th> tags
            plain_text = re.sub(
                r'(<t[dh]\b[^>]*)(>)',
                r'\1 style="border: 1px solid black; padding: 4px;"\2',
                plain_text
            )
        print('palin_text',plain_text)

        # if plain_text:
        #     escaped_text = plain_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        #     body = "<p>" + escaped_text.replace("\n", "<br>") + "</p>"
        # else:
        #     body = ""
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        cc_emails = []
        if application.engineer_id and application.engineer_id.email:
            cc_emails.append(application.engineer_id.email)
        if kwargs.get('secondary_email'):
            cc_emails.append(kwargs.get('secondary_email'))
        mail_values = {
            'subject': subject,
            'body_html': plain_text,
            'email_from': 'Svc_Ecas@sgs.com',

            'email_to': email_to,
            'attachment_ids': [(4, attachement.id)] if attachement else None,
            'email_cc': ', '.join(cc_emails),
        }
        request.env['mail.mail'].sudo().create(mail_values).sudo().send()
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': ' Mail sent',
            'event_date': formatted_time,
            'description': f" Mail  sent by {request.env.user.name} to {application.partner_id.name}",
        })
        application.write({
            'timeline_event_ids': [(4, timeline.id)],
            'state':'send_back'
        })
        communication = request.env['sgs.communication'].sudo().create({
            'subject':subject,
            'email_to':email_to,
            'sec_email_to':', '.join(cc_emails),
            'content':plain_text,
            'application_id':application.id,
            'attachment':[(4, attachement.id)] if attachement else None,
        }
        )
        application.end_time = fields.Datetime.now()
        if application.start_time:
            start_time = fields.Datetime.from_string(application.start_time)
            end_time = fields.Datetime.from_string(application.end_time)
            time_diff = timedelta(0)
            current_time = start_time
            while current_time < end_time:
                if current_time.weekday() < 5:
                    work_start = datetime.combine(current_time.date(), datetime.min.time()) + timedelta(
                        hours=8)
                    work_end = datetime.combine(current_time.date(), datetime.min.time()) + timedelta(
                        hours=17)
                    day_start = max(current_time, work_start)
                    day_end = min(end_time, work_end)
                    if day_start < day_end:
                        time_diff += day_end - day_start
                current_time += timedelta(days=1)
                current_time = current_time.replace(hour=0, minute=0, second=0, microsecond=0)
            total_seconds = int(time_diff.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            application.elapsed_time = f"{hours:02}:{minutes:02}:{seconds:02}"
        application.start_time = False
        return request.render('kg_sgs_application.thank_you_template')

    @http.route('/application/check/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def check_application_form(self, **kwargs):
        senior = request.env['res.users'].sudo().browse(int(kwargs.get('senior_ce')))
        remarks = kwargs.get('remarks')
        invoice_no = kwargs.get('invoice_no')
        template = request.env['sgs.evaluation'].sudo().browse(int(kwargs.get('template'))) if kwargs.get(
            'template') else False
        application = request.env['sgs.application'].sudo().browse(int(kwargs.get('application_ids')))
        file = request.httprequest.files.get('file-upload')
        if not application.document_ids and not file:
            return request.render('kg_sgs_application.error_pop', {
                'error_message': 'There is no Checklist Found',
                'application_id': application.id,
            })
        pattern = r"<FileStorage: '([^']*)' \('([^']*)'\)>"
        match = re.search(pattern, str(file))
        attachment = None
        if match:
            filename = match.group(1)
            content_type = match.group(2)
            attachment = request.env['ir.attachment'].sudo().create({
                'name': filename,
                'public': True,
                'datas': base64.b64encode(file.read()),
                'mimetype': content_type
            })
        if not application.engineer_id:
            return request.render('kg_sgs_application.error_pop', {
                'error_message': 'This application is missing a Conformity engineer.',
                'application_id': application.id,
            })
        if not senior:
            return request.render('kg_sgs_application.error_pop', {
                'error_message': 'This application is missing a Senior Conformity Engineer.',
                'application_id': application.id,
            })
        products = request.env['sgs.product'].sudo().search([('id', 'in', application.product_ids.ids)])
        incomplete_products = products.filtered(
            lambda p: not (
                    p.name and p.brand_name and p.standard_ids and p.model_no and p.dimension_size and p.test_report_date and p.test_report and p.factory and p.country_id))
        if incomplete_products:
            return request.render('kg_sgs_application.error_pop', {
                'error_message': 'Some product lines have missing data. Please review them.',
                'application_id': application.id,
            })
        # Update the application
        application.sudo().write({
            'senior_engineer_id': senior.id,
            'remarks': remarks,
            'evaluation_id': template.id if template else False,
            'invoice_no': invoice_no,
            'state': 'wait',
            'document_ids': [(4, attachment.id)] if attachment else None,
        })
        # Send email to the senior engineer
        if senior:
            mail_id = senior.partner_id.email
            mail_values = {
                'subject': 'Notification: Application {} Assigned to You'.format(application.name),
                'body_html': '''
                    <p>Dear {},</p>
                    <p>We are pleased to inform you that the application {} has been assigned to you as the Senior Conformity Engineer.</p>
                    <p>Please review the details and take any necessary actions.</p>
                    <p>Best regards,<br/>{}</p>
                '''.format(senior.name, application.name, request.env.company.name),
                'email_to': mail_id,
            }
            request.env['mail.mail'].sudo().create(mail_values).send()
        # Log the timeline event
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'Application submitted to senior conformity engineer',
            'event_date': formatted_time,
            'description': '{} submitted the application to {}.'.format(user.name, senior.name),
        })
        application.sudo().write({
            'timeline_event_ids': [(4, timeline.id)]
        })
        application.end_time = fields.Datetime.now()
        if application.start_time:
            start_time = fields.Datetime.from_string(application.start_time)
            end_time = fields.Datetime.now()
            application.end_time = end_time
            time_diff = timedelta(0)
            current_time = start_time
            while current_time < end_time:
                if current_time.weekday() < 5:
                    work_start = datetime.combine(current_time.date(), datetime.min.time()) + timedelta(hours=8)
                    work_end = datetime.combine(current_time.date(), datetime.min.time()) + timedelta(hours=17)
                    day_start = max(current_time, work_start)
                    day_end = min(end_time, work_end)
                    if day_start < day_end:
                        time_diff += day_end - day_start
                current_time += timedelta(days=1)
                current_time = current_time.replace(hour=0, minute=0, second=0, microsecond=0)
            new_total_seconds = int(time_diff.total_seconds())
            previous_elapsed = application.elapsed_time or "00:00:00"
            prev_hours, prev_minutes, prev_seconds = map(int, previous_elapsed.split(':'))
            prev_total_seconds = prev_hours * 3600 + prev_minutes * 60 + prev_seconds
            total_seconds = new_total_seconds + prev_total_seconds
            total_hours = total_seconds // 3600
            total_minutes = (total_seconds % 3600) // 60
            total_secs = total_seconds % 60
            application.elapsed_time = f"{total_hours:02}:{total_minutes:02}:{total_secs:02}"
        return f"""
            <script>
                alert("Checklist submitted successfully!");
                window.location.href = "/my/application";
            </script>
        """
    @http.route('/application/check/senior/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def check_application_form_senior(self, **kwargs):
        application = request.env['sgs.application'].sudo().browse( int(kwargs.get('application')))
        application.sudo().write({
            'description':kwargs.get('description')
        })
        return request.render('kg_sgs_application.thank_you_template')

    @http.route('/application/certificate/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def certificate_application_form(self, **kwargs):
        application = request.env['sgs.application'].sudo().browse( int(kwargs.get('application')))
        certificate  = request.env['sgs.certi'].sudo().search([('name','=',kwargs.get('reference_no'))])
        if kwargs.get('expiry_date') and kwargs.get('issue_date'):
            expiry_date = kwargs.get('expiry_date')
            issue_date = kwargs.get('issue_date')
            if expiry_date < issue_date:
                return request.render('kg_sgs_application.template_with_alert', {
                    'alert_message': "The expiry date cannot be earlier than the issue date. Please enter a valid date.",
                })
        if certificate:
            certificate.sudo().write({
                'certi_number': kwargs.get('certificate_no'),
                'issue_date': kwargs.get('issue_date'),
                'exp_date': kwargs.get('expiry_date'),
                'tax_invoice': kwargs.get('tax_invoice'),
            })
        else:
            certificate = request.env['sgs.certi'].sudo().create({
            'name': kwargs.get('reference_no'),
            'certi_number': kwargs.get('certificate_no'),
            'issue_date': kwargs.get('issue_date'),
            'exp_date': kwargs.get('expiry_date'),
            'tax_invoice': kwargs.get('tax_invoice'),})
        application.sudo().write({
            'certificate_id':certificate.id,
            'state':'completed'
        })
        email = application.partner_id.email
        company_name = request.env.company.name
        mail_values = {
            'subject': 'Certificate issued',
            'body_html': '''
                        <p>Dear {},</p>
                        <p>This is to inform you that your Certificate has been issued</p>
                        <p>If you need further details or have any questions, please reach out to us.</p>
                        <p>Best regards,<br/>{}</p>
                    '''.format(application.partner_id.name, company_name),
            'email_to': email,
        }
        user = request.env.user
        user_tz = pytz.timezone(user.partner_id.tz or 'UTC')
        current_time_utc = fields.Datetime.now()
        localized_time = pytz.utc.localize(current_time_utc).astimezone(user_tz)
        formatted_time = localized_time.strftime('%Y-%m-%d %H:%M:%S')
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'Certificate has been issued',
            'event_date': formatted_time,
            'description': f"Certificate has been issued by {request.env.user.name}",
        })
        application.sudo().write({
            'timeline_event_ids': [(4, timeline.id)]
        })
        # mail = request.env['mail.mail'].sudo().create(mail_values)
        # mail.send()
        return request.render('kg_sgs_application.thank_you_template')

    @http.route('/application/timeline/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def timeline_form(self,**kwargs):
        print(kwargs)

    @http.route('/application/timeline/data', type='json', auth='public')
    def get_application_timeline(self, application_id):
        timeline_data = request.env['sgs.application'].get_application_timeline(application_id)
        return timeline_data

    @http.route('/download/excel/form', type='http', auth='user', website=True)
    def download_excel(self, **kw):
        search_domain = []
        if kw.get('application_id'):
            search_domain.append(('id', '=', kw.get('application_id')))
        applications = request.env['sgs.application'].sudo().search(search_domain)
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Products')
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
        worksheet.set_column('A:A', 20)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 20)
        worksheet.set_column('E:E', 30)
        worksheet.set_column('F:F', 15)
        worksheet.set_column('G:G', 20)
        worksheet.set_column('H:H', 20)
        worksheet.set_column('I:I', 20)
        worksheet.set_column('J:J', 20)
        headers = ['Brand', 'Model', 'Dimension/Size', 'Barcode', 'Description', 'Report Date',
                   'Test Report', 'Factory', 'Standard', 'Country']
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)
        date_format = workbook.add_format({'num_format': 'yyyy-mm-dd', 'border': 1})
        row = 1
        for application in applications:
            for product in application.product_ids:
                worksheet.write(row, 0, product.brand_name or '', cell_format)
                worksheet.write(row, 1, product.model_no or '', cell_format)
                worksheet.write(row, 2, product.dimension_size or '', cell_format)
                worksheet.write(row, 3, product.barcode or '', cell_format)
                worksheet.write(row, 4, product.name or '', cell_format)
                if product.test_report_date:
                    worksheet.write_datetime(row, 5, product.test_report_date, date_format)
                else:
                    worksheet.write(row, 5, '', cell_format)
                worksheet.write(row, 6, product.test_report or '', cell_format)
                worksheet.write(row, 7, product.factory or '', cell_format)
                worksheet.write(row, 8, product.standard_name or '', cell_format)
                worksheet.write(row, 9, product.country_id.name if product.country_id else '', cell_format)
                row += 1
        workbook.close()
        output.seek(0)
        filename = f"{applications[0].name.replace(' ', '_')}.xlsx"
        response = request.make_response(output.read(),
                                         headers=[
                                             ('Content-Disposition', f'attachment; filename={filename}'),
                                             ('Content-Type',
                                              'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                                         ])
        return response

    @http.route('/duplicate/application', type='json', auth='public', methods=['POST'])
    def duplicate_application(self, application_id):
        try:
            application = request.env['sgs.application'].sudo().browse(int(application_id))
            if not application.exists():
                return {'status': 'error', 'message': 'Application not found'}
            new_application = application.copy(default={
                'parent_id': application.id
            })
            return {
                'status': 'success',
                'new_application_id': new_application.id
            }
        except Exception as e:
            return {'status': 'error', 'message': str(e)}

    @http.route('/fetch_product_data', type='json', auth='user')
    def fetch_product_data(self, product_id):
        try:
            product = request.env['sgs.product'].sudo().browse(int(product_id))
            if product.exists():
                product_data = {
                    'description': product.name or '',
                    'brand': product.brand_name or '',
                    'model': product.model_no or '',
                    'report_date': product.test_report_date or '',
                    'test_report': product.test_report or '',
                    'standard_id': product.standard_id.id or '',
                    'standard_ids': product.standard_ids.ids or '',
                    'factory': product.factory or '',
                    'dimension': product.dimension_size or '',
                    'barcode': product.barcode or '',
                    'country_id': product.country_id.id or False,
                }
                return {'success': True, 'data': product_data}
            else:
                return {'success': False, 'error': 'Product not found'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/update_product_data', type='json', auth='user')
    def update_product_data(self, **kwargs):
        try:
            product_id = kwargs.get('product_id')
            if not product_id:
                return {'success': False, 'error': 'Missing product ID'}
            product = request.env['sgs.product'].sudo().browse(int(product_id))
            if product.exists():
                update_values = {key: value for key, value in kwargs.items() if key != 'product_id' and value}
                if update_values.get('standard_ids'):
                    standard = update_values['standard_ids']
                    update_values['standard_ids'] =[(6,0,standard)]
                    std_name = request.env['sgs.standard'].browse(standard)
                    standard_name = std_name.mapped('name')
                    joined_names = ', '.join(standard_name)
                    update_values['standard_name'] =joined_names
                if update_values:
                    product.write(update_values)
                    return {'success': True}
                else:
                    return {'success': False, 'error': 'No valid fields to update'}
            else:
                return {'success': False, 'error': 'Product not found'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    @http.route('/application/<int:application_id>/remove_document/<int:document_id>', type='json', auth='user',methods=['POST'])
    def remove_document(self, application_id, document_id):
        application = request.env['sgs.application'].sudo().browse(application_id)
        if application.exists():
            document = request.env['ir.attachment'].sudo().browse(document_id)
            if document in application.document_ids:
                application.write({'document_ids': [(2, document.id)]})
                return {'success': True, 'message': 'Document removed successfully'}
        return {'success': False, 'message': 'Failed to remove document'}

    @http.route('/get_applications', type='json', auth='user', methods=['POST'])
    def get_applications(self, brand_model_pairs):
        if not brand_model_pairs:
            return {'error': 'Missing brand and model pairs'}
        # Build a clean OR domain for brand and model pairs
        product_domain = []
        for brand_name, model_no in brand_model_pairs:
            product_domain.append(('brand_name', '=', brand_name))
            product_domain.append(('model_no', '=', model_no))
            if len(brand_model_pairs) > 1:
                product_domain.insert(0, '|')
        if len(brand_model_pairs) == 1:
            product_domain.pop(0)
        product_ids = request.env['sgs.product'].sudo().search(product_domain,limit=3).ids
        if not product_ids:
            return {'applications': []}
        applications = request.env['sgs.application'].sudo().search([
            ('product_ids', 'in', product_ids)
        ])
        application_data = [{
            'name': app.name,
            'certificate_no': app.certificate_no,
            'engineer_name': app.engineer_id.name if app.engineer_id else 'N/A'
        } for app in applications]
        return {'applications': application_data}

    @http.route(['/application/send_mail'], type='json', auth="user")
    def send_application_mail(self, application_id, state, reason=None):
        """Send email notification to member when application is approved or rejected"""
        application = request.env['sgs.application'].sudo().browse(int(application_id))
        print(application,'application')
        print(state,'stateeeeeeeeeeeeeeeeeeeeeeeeeee')

        if not application.exists():
            return {'status': 'error', 'message': 'Application not found'}

        subject = ''
        body = ''
        if state == 'approved':
            subject = f"Your Application {application.name} has been Approved"
            body = f"""
                    Dear {application.partner_id.name},<br/><br/>
                    Your application <b>{application.name}</b> has been approved.<br/>
                    Thank you.
                """
        elif state == 'rejected':
            subject = f"Your Application {application.name} has been Rejected"
            body = f"""
                    Dear {application.partner_id.name},<br/><br/>
                    Your application <b>{application.name}</b> has been rejected.<br/>
                    <b>Reason:</b> {reason or 'No reason provided.'}<br/>
                    Thank you.
                """

        if not subject or not body:
            return {'status': 'error', 'message': 'Invalid state'}

        mail_values = {
            'subject': subject,
            'body_html': body,
            'email_to': application.partner_id.email,
            'email_from': request.env.user.email or 'noreply@example.com',
        }
        mail = request.env['mail.mail'].sudo().create(mail_values)
        mail.sudo().send()

        return {'status': 'success', 'message': f'Email sent to {application.partner_id.email}'}
