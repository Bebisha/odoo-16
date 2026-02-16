import base64
import logging

from numpy.distutils.from_template import template_re

from odoo.http import request, Controller, route
from odoo import http, fields
import re

from datetime import datetime

from odoo.service.wsgi_server import application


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

        partners = request.env['res.partner'].sudo().search([('is_company', '=', True)])
        sequence = final_sequence
        prod_category = request.env['sgs.product.category'].sudo().search([])
        sub_category = request.env['sgs.sub.category'].sudo().search([])
        section = request.env['sgs.section'].sudo().search([])
        users = request.env['res.users'].sudo().search([])
        group_id = request.env.ref('kg_sgs_application.application_senior_engineer_access').id
        sce_users = request.env['res.users'].search([('groups_id', 'in', group_id)])
        products = request.env['sgs.product'].sudo().search([])
        templates = request.env['sgs.evaluation'].sudo().search([])
        if application:
            partners = application.partner_id
            section = application.section_id




        values = {
            'partners': partners,
            'prod_categories': prod_category,
            'sub_categories': sub_category,
            'sections': section,
            'products': products,
            'users': users,
            'sce_users': sce_users,
            'sequence': sequence,
            'templates':templates,
            'application': application,
        }

        return request.render('kg_sgs_application.web_form_template', values)

    @http.route('/booking/create_partner', type='json', auth='public', website=True)
    def create_partner(self, **kwargs):
        name = kwargs.get('name')
        phone = kwargs.get('phone')
        email = kwargs.get('email')

        try:
            partner = request.env['res.partner'].sudo().create({
                'name': name,
                'phone': phone,
                'email': email,
                'is_company':True,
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

    @http.route('/application/submit/form/', type='http', csrf=False, auth="public", methods=['POST', 'GET'], website=True)
    def submit_form(self, **kwargs):

        attention_ids = request.httprequest.form.getlist('attention')
        attention_ids = [int(id) for id in attention_ids]
        application_id = kwargs.get('application_id')
        # partner_id = kwargs.get('partner')
        # if partner_id is None:
        #     print("ooooooooooooooooooo")
        #     raise ValueError("Partner ID is required.")
        # partner = request.env['res.partner'].browse([int(partner_id)])

        partner = request.env['res.partner'].browse([int(kwargs.get('partner'))])
        section = request.env['sgs.section'].browse([int(kwargs.get('section'))])
        prod_category = request.env['sgs.product.category'].browse([int(kwargs.get('pro_cate'))])
        sub_category = request.env['sgs.sub.category'].browse([int(kwargs.get('sub_cate'))])
        service_type = kwargs.get('service_type')
        sequence = request.env['ir.sequence'].sudo().next_by_code('sgs.portal.app')



        products = []
        i = 0
        while f'product_{i}' in kwargs:
            test_report_date_str = kwargs.get(f'test_report_date_{i}')
            products.append((0, 0, {
                'name': kwargs.get(f'product_{i}'),
                'brand_name': kwargs.get(f'brand_name_{i}'),
                'model_no': kwargs.get(f'model_no_{i}'),
                'test_report_date': test_report_date_str,
                'test_report': kwargs.get(f'test_report_{i}'),
                'factory': kwargs.get(f'factory_{i}'),
            }))
            i += 1


        application = request.env['sgs.application'].sudo().create({
            'name_bool': True,

            'attention_ids': attention_ids,
            'partner_id': partner.id,
            'section_id': section.id,
            'service_type': service_type,
            'product_category_id': prod_category.id,
            'sub_category_id': sub_category.id,
            'product_ids': products,
            'name':sequence,
        })


        return request.render('kg_sgs_application.thank_you_template'
            )

    @http.route('/application/readonly/submit/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def submit_readonly_form(self, **kwargs):

        application = request.env['sgs.application'].browse(int(kwargs.get('application')))
        file = request.httprequest.files.get('file-upload')
        pattern = r"<FileStorage: '([^']*)' \('([^']*)'\)>"
        match = re.search(pattern, str(file))
        application.start_time = fields.Datetime.now()
        application.end_time = False

        if match:
            filename = match.group(1)
            content_type = match.group(2)

            attachement = request.env['ir.attachment'].sudo().create({
                'name':filename,
                'datas':base64.b64encode(file.read()),
                'mimetype':content_type

            })
            if file:
                application.write({
                    'attachment_ids': [(4,attachement.id)]
                })
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'Customer is replayed',
            'event_date': fields.Datetime.now(),
            'description': "Customer is replayed To your mail",
        })
        application.sudo().write({
            'timeline_event_ids': [(4, timeline.id)]
        })




        return request.render('kg_sgs_application.thank_you_template')


    @http.route('/application/email/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def application_email_form(self, **kwargs):
        application = request.env['sgs.application'].browse(int(kwargs.get('application')))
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
                'mimetype': content_type

            })

        cc_emails = [kwargs.get('secondary_email')]
        body = kwargs.get('content')

        mail_values = {
            'subject': subject,
            'body_html': body,
            'email_to': email_to,
            'attachment_ids': [(4, attachement.id)] if attachement else None,
            'email_cc': ', '.join(cc_emails),
        }
        request.env['mail.mail'].sudo().create(mail_values).sudo().send()
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'The Mail is sent',
            'event_date': fields.Datetime.now(),
            'description': f"The Mail is sent by {request.env.user.name} to {application.partner_id.name}",
        })
        application.write({
            'timeline_event_ids': [(4, timeline.id)],
            'state':'send_back'
        })
        application.end_time = fields.Datetime.now()
        if application.start_time:
            time_diff = fields.Datetime.from_string(application.end_time) - fields.Datetime.from_string(
                application.start_time)
            total_seconds = int(time_diff.total_seconds())

            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60

            application.elapsed_time = f"{hours:02}:{minutes:02}:{seconds:02}"

        return request.render('kg_sgs_application.thank_you_template')


    @http.route('/application/check/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def check_application_form(self, **kwargs):

        senior = request.env['res.users'].browse(int(kwargs.get('senior_ce')))
        remarks = kwargs.get('remarks')
        invoice_no = kwargs.get('invoice_no')
        template = request.env['sgs.evaluation'].browse(int(kwargs.get('template')))
        application = request.env['sgs.application'].browse( int(kwargs.get('application_ids')))
        file = request.httprequest.files.get('file-upload')
        pattern = r"<FileStorage: '([^']*)' \('([^']*)'\)>"
        match = re.search(pattern, str(file))
        attachement = None
        if match:
            filename = match.group(1)
            content_type = match.group(2)

            attachement = request.env['ir.attachment'].sudo().create({
                'name': filename,
                'datas': base64.b64encode(file.read()),
                'mimetype': content_type

            })

        application.sudo().write({
            'senior_engineer_id':senior.id,
            'remarks':remarks,
            'evaluation_id':template.id,
            'invoice_no':invoice_no,
            'state':'wait',
            'document_ids': [(4, attachement.id)] if attachement else None,


        })
        if senior:
            mail_id = senior.partner_id.email
            mail_values = {
                'subject': 'Notification: Application {} Assigned to You'.format(application.name),
                'body_html': '''
                    <p>Dear {},</p>
                    <p>We are pleased to inform you that the application {} has been assigned you as the Senior Conformity Engineer</p>
                    <p>Please review the details and take any necessary actions.</p>
                    <p>Best regards,<br/>{}</p>
                '''.format(senior.name, application.name,request.env.company.name),

                'email_to': mail_id,
            }

            request.env['mail.mail'].sudo().create(mail_values).send()

            timeline = request.env['application.timeline.event'].sudo().create({
                'application_id': application.id,
                'event_name': 'Application submitted To Senior Conformity Engineer',
                'event_date': fields.Datetime.now(),
                'description': '{} submitted the application to {}.'.format(request.env.user.name, senior.name),
            })
            application.write({
                'timeline_event_ids': [(4, timeline.id)]
            })

            if application.elapsed_time:
                existing_hours, existing_minutes, existing_seconds = map(int, application.elapsed_time.split(':'))
                application.end_time = fields.Datetime.now()
                if application.start_time:
                    time_diff = fields.Datetime.from_string(application.end_time) - fields.Datetime.from_string(
                        application.start_time)
                    total_seconds = int(time_diff.total_seconds())

                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    seconds = total_seconds % 60
                    hours+=existing_hours
                    minutes+=existing_minutes
                    seconds+=existing_seconds
                    application.elapsed_time = f"{hours:02}:{minutes:02}:{seconds:02}"


        application.def_onchange_template()

        return request.redirect(f'/booking/form?application_id={application.id}')

    @http.route('/application/check/senior/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def check_application_form_senior(self, **kwargs):
        application = request.env['sgs.application'].browse( int(kwargs.get('application')))
        application.sudo().write({
            'description':kwargs.get('description')
        })
        return request.render('kg_sgs_application.thank_you_template')

    @http.route('/application/certificate/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def certificate_application_form(self, **kwargs):
        application = request.env['sgs.application'].browse( int(kwargs.get('application')))
        certificate  = request.env['sgs.certi'].search([('name','=',kwargs.get('reference_no'))])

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
        timeline = request.env['application.timeline.event'].sudo().create({
            'application_id': application.id,
            'event_name': 'Certificate has been issued',
            'event_date': fields.Datetime.now(),
            'description': f"Certificate has been issued by {request.env.user.name}",
        })

        application.write({
            'timeline_event_ids': [(4, timeline.id)]
        })

        mail = request.env['mail.mail'].sudo().create(mail_values)
        mail.send()

        return request.render('kg_sgs_application.thank_you_template')

    @http.route('/application/timeline/form', type='http', csrf=False, auth="public", methods=['POST', 'GET'],
                website=True)
    def timeline_form(self,**kwargs):
        print(kwargs)

    @http.route('/application/timeline/data', type='json', auth='public')
    def get_application_timeline(self, application_id):
        timeline_data = request.env['sgs.application'].get_application_timeline(application_id)
        return timeline_data







