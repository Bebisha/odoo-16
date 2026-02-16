
from odoo.http import request, Controller, route
from odoo import http
from datetime import datetime, timedelta
import pandas as pd


import re

from datetime import datetime

class UpdateApplicationController(http.Controller):

    @http.route('/import/update/application', type='http', auth='user', website=True)
    def update_applications(self, **kwargs):

        return request.render('kg_sgs_application.template_update_application')


    @http.route('/import/update/application/form', type='http', auth='public', website=True)
    def update_applications_form(self, **kwargs):

        def convert_to_date(value):
            """Convert Excel serial date or '%d-%m-%Y' string to a datetime object."""
            try:
                if isinstance(value, (int, float)):  # Handle Excel serial date
                    base_date = datetime(1899, 12, 30)  # Excel base date
                    return base_date + timedelta(days=value)
                elif isinstance(value, str):  # Handle date in string format
                    return datetime.strptime(value, '%d-%m-%Y')
            except Exception as e:
                raise ValueError(f"Unable to parse the date value '{value}': {e}")

        grouped_data = {}
        last_reference_group = None

        fields_to_group = ['slno','product', 'brand', 'modelno', 'testreportdate', 'testreport', 'factory','dimension','barcode','country','standard',]
        other_fields = ['section', 'service', 'prodcategory',
                        'subcategory','payment','engineer','certificateref','certificateno','issuedate',
                        'expirydate','taxinvoice',]

        for key, value in kwargs.items():
            if key == 'document' or not key.startswith(
                    ('reference', 'company', 'service', 'prodcategory', 'subcategory','payment','engineer',
                     'certificateref','certificateno','issuedate','expirydate','taxinvoice', 'section', 'product',
                     'brand','slno', 'modelno', 'testreportdate','testreport', 'factory','dimension','barcode','country','standard')):
                continue

            if '_' in key:
                base_key, group_id = key.split('_', 1)
            else:
                base_key = key
                group_id = None

            if base_key == 'reference' and value:
                grouped_data[group_id] = {
                    'reference': value,
                    'company': kwargs.get(f'company_{group_id}', ''),
                    # 'customer': kwargs.get(f'customer_{group_id}', ''),
                    'service': kwargs.get(f'service_{group_id}', ''),
                    'certificateref': kwargs.get(f'certificateref_{group_id}', ''),
                    'certificateno': kwargs.get(f'certificateno_{group_id}', ''),
                    'issuedate': kwargs.get(f'issuedate_{group_id}', ''),
                    'expirydate': kwargs.get(f'expirydate_{group_id}', ''),
                    'taxinvoice': kwargs.get(f'taxinvoice_{group_id}', ''),
                    'section': kwargs.get(f'section_{group_id}', ''),
                    'prodcategory': kwargs.get(f'prodcategory_{group_id}', ''),
                    'subcategory': kwargs.get(f'subcategory_{group_id}', ''),
                    'payment': kwargs.get(f'payment_{group_id}', ''),
                    'engineer': kwargs.get(f'engineer_{group_id}', ''),
                    'products': [],
                }
                last_reference_group = grouped_data[group_id]

            elif base_key in fields_to_group:
                if last_reference_group:
                    field_info = {base_key: value}
                    last_reference_group['products'].append(field_info)

            elif base_key in other_fields:
                if group_id and group_id in grouped_data:
                    grouped_data[group_id][base_key] = value
                else:
                    grouped_data[group_id] = {
                        'reference': '',
                        'company': '',
                        # 'customer': '',
                        'service': '',
                        'section': '',
                        'prodcategory': '',

                        'subcategory': '',
                        'engineer': '',
                        'payment': '',
                        'certificateref': '',
                        'certificateno': '',
                        'issuedate': '',
                        'expirydate': '',
                        'taxinvoice': '',
                        'products': []
                    }
                    grouped_data[group_id][base_key] = value

        cleaned_grouped_data = {}
        for group_id, data in grouped_data.items():
            cleaned_grouped_data[group_id] = {
                'reference': data['reference'],
                'company': data['company'],
                # 'customer': data['customer'],
                'service': data['service'],
                'section': data['section'],
                'prodcategory': data['prodcategory'],
                'subcategory': data['subcategory'],
                'engineer': data['engineer'],
                'certificateref':  data['certificateref'],
                'certificateno':  data['certificateno'],
                'issuedate':  data['issuedate'],
                'expirydate':  data['expirydate'],
                'taxinvoice': data['taxinvoice'],
                'payment': data['payment'],
                'products': data['products'],
            }

        filtered_data = {group_id: data for group_id, data in cleaned_grouped_data.items() if data['reference']}

        for company_id, data in filtered_data.items():
            certificate_id = False

            if data['certificateref']:
                certificate = request.env['sgs.certi'].sudo().search([('name', '=', data['certificateref'])])
                try:
                    if data.get('issuedate'):
                        issue_date = convert_to_date(data['issuedate']).strftime('%Y-%m-%d')
                    if data.get('expirydate'):
                        expiry_date = convert_to_date(data['expirydate']).strftime('%Y-%m-%d')

                except ValueError as e:
                    print(f"Error: {e}")

                if not certificate:

                    certificate_id = request.env['sgs.certi'].sudo().create({
                        'name':data['certificateref'],
                        'certi_number':data['certificateno'],
                        'tax_invoice':data['taxinvoice'],
                        'issue_date': '2024-11-21',
                        'exp_date': '2024-11-21',

                    })
                else:
                    certificate.sudo().write({
                        'certi_number': data['certificateno'] or certificate.certi_number,
                        'tax_invoice': data['taxinvoice'] or certificate.tax_invoice,
                        'issue_date':  certificate.issue_date or '',
                        'exp_date': certificate.exp_date or '',

                    })
                    certificate_id = certificate


            application = request.env['sgs.application'].sudo().search([('name', '=', data['reference'])])

            models = {
                'res.partner': 'company',
                'sgs.section': 'section',
                'sgs.sub.category': 'subcategory',
                'res.users': 'engineer',
                'sgs.product.category': 'prodcategory'
            }


            if application:
                record_ids = {}
                for model_name, field_name in models.items():
                    if data.get(field_name):
                        record = request.env[model_name].sudo().search([('name', '=', data[field_name])], limit=1)
                        if not record and model_name != 'res.users':
                            record = request.env[model_name].sudo().create({'name': data[field_name]})
                        record_ids[f'{model_name}_id'] = record.id if record else None

                if data.get('engineer'):
                    engineer = request.env['res.users'].sudo().search([('name', '=', data['engineer'])], limit=1)
                    if engineer:
                        record_ids['res.users_id'] = engineer.id

                update_values = {
                    'partner_id': record_ids.get('res.partner_id', application.partner_id.id),
                    'certificate_id': certificate_id.id if certificate_id else False,
                    'section_id': record_ids.get('sgs.section_id', application.section_id.id),
                    'sub_category_id': record_ids.get('sgs.sub.category_id', application.sub_category_id.id),
                    'product_category_id': record_ids.get('sgs.product_category_id',
                                                          application.product_category_id.id),
                    'engineer_id': record_ids.get('res.users_id', application.engineer_id.id)  # Updated engineer_id
                }

                if data.get('service').lower() in ('ecas', 'eqm'):
                    update_values['service_type'] = data['service'].lower()

                application.write(update_values)
                if data['payment']:
                    if data['payment'] in ['credit', 'no credit']:

                        application.sudo().write({
                            'state':'payment_done',
                            # 'payment':data['payment'],

                        })
                product_ids = []
                products = data['products']
                product_list = []
                temp_product = {}
                for product in products:
                    for key, value in product.items():
                        temp_product[key] = value
                        if len(temp_product) == 11:
                            product_list.append(temp_product)
                            temp_product = {}
                for product in product_list:
                    sl_no = product.get('slno')
                    if sl_no:
                        country_id = False
                        standard_ids = []
                        if product.get('standard'):
                            standard_names = product.get('standard').split(',')  # Split by comma
                            for standard_name in standard_names:
                                standard_name = standard_name.strip()
                                standard = request.env['sgs.standard'].sudo().search([('name', '=', standard_name)],
                                                                                     limit=1)
                                if not standard:
                                    standard = request.env['sgs.standard'].sudo().create({'name': standard_name})
                                standard_ids.append(standard.id)

                        if product.get('country'):
                            country_id = request.env['res.country'].sudo().search(
                                [('name', '=', product.get('country'))], limit=1)
                            if not country_id:
                                country_id = request.env['res.country'].sudo().create(
                                    {'name': product.get('country')})
                        test_report_date_str = None
                        if product.get('testreportdate'):

                            test_report_date_str = product.get('testreportdate', '')
                            serial_date = int(test_report_date_str)
                            if serial_date > 59:
                                serial_date -= 2

                            test_report_date_str = pd.to_datetime(serial_date, origin='1900-01-01', unit='D').date()
                        new_product = request.env['sgs.product'].sudo().create({
                            'name': product.get('product'),
                            'brand_name': product.get('brand'),
                            'model_no': product.get('modelno'),
                            'test_report_date': test_report_date_str,
                            'test_report': product.get('testreport'),
                            'factory': product.get('factory'),
                            'dimension_size': product.get('dimension'),
                            'barcode': product.get('barcode'),
                            'country_id': country_id.id if country_id else None,
                            'standard_ids': [(6, 0, standard_ids)],
                        })

                        product_ids.append(new_product.id)

                application.write({'product_ids': [(6, 0, product_ids)]})


        return request.render('kg_sgs_application.thank_you_template')