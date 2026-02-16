
import base64
import logging

from numpy.distutils.from_template import template_re
from zeep.exceptions import ValidationError

from odoo.http import request, Controller, route
from odoo import http
import re

from datetime import datetime

from odoo.service.wsgi_server import application


class UpdateApplicationController(http.Controller):

    @http.route('/import/update/application', type='http', auth='user', website=True)
    def update_applications(self, **kwargs):

        return request.render('kg_sgs_application.template_update_application')


    @http.route('/import/update/application/form', type='http', auth='public', website=True)
    def update_applications_form(self, **kwargs):

        grouped_data = {}
        last_reference_group = None  # Variable to keep track of the last seen reference group

        # Fields to group
        fields_to_group = ['slno','product', 'brand', 'modelno', 'testreportdate', 'testreport', 'factory']
        other_fields = ['section', 'service', 'customer', 'prodcategory',
                        'subcategory','payment']  # Add other fields you want to include

        for key, value in kwargs.items():
            # Skip if the key is not related to references or fields of interest
            if key == 'document' or not key.startswith(
                    ('reference', 'company', 'customer', 'service', 'prodcategory', 'subcategory','payment', 'section', 'product',
                     'brand','slno', 'modelno', 'testreportdate', 'testreport', 'factory')):
                continue

            if '_' in key:
                base_key, group_id = key.split('_', 1)
            else:
                base_key = key
                group_id = None

            # Check if the key represents a reference
            if base_key == 'reference' and value:
                # Create a new group if a new reference is found
                grouped_data[group_id] = {
                    'reference': value,
                    'company': kwargs.get(f'company_{group_id}', ''),
                    'customer': kwargs.get(f'customer_{group_id}', ''),
                    'service': kwargs.get(f'service_{group_id}', ''),
                    'section': kwargs.get(f'section_{group_id}', ''),
                    'prodcategory': kwargs.get(f'prodcategory_{group_id}', ''),
                    'subcategory': kwargs.get(f'subcategory_{group_id}', ''),
                    'payment': kwargs.get(f'payment_{group_id}', ''),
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
                        'customer': '',
                        'service': '',
                        'section': '',
                        'prodcategory': '',
                        'subcategory': '',
                        'payment': '',
                        'products': []
                    }
                    grouped_data[group_id][base_key] = value

        cleaned_grouped_data = {}
        for group_id, data in grouped_data.items():
            cleaned_grouped_data[group_id] = {
                'reference': data['reference'],
                'company': data['company'],
                'customer': data['customer'],
                'service': data['service'],
                'section': data['section'],
                'prodcategory': data['prodcategory'],
                'subcategory': data['subcategory'],
                'payment': data['payment'],
                'products': data['products'],
            }

        filtered_data = {group_id: data for group_id, data in cleaned_grouped_data.items() if data['reference']}

        for company_id, data in filtered_data.items():
            application = request.env['sgs.application'].search([('name', '=', data['reference'])])
            models = {
                'res.partner': 'company',
                'sgs.section': 'section',
                'sgs.sub.category': 'subcategory',
                'sgs.product.category': 'prodcategory'
            }


            if application:
                record_ids = {}
                for model_name, field_name in models.items():
                    if data.get(field_name):
                        record = request.env[model_name].search([('name', '=', data[field_name])])
                        if not record:
                            record = request.env[model_name].create({'name': data[field_name]})
                        record_ids[f'{model_name}_id'] = record.id
                update_values = {
                    'partner_id': record_ids.get('res.partner_id', application.partner_id.id),
                    'section_id': record_ids.get('sgs.section_id', application.section_id.id),
                    'sub_category_id': record_ids.get('sgs.sub.category_id', application.sub_category_id.id),
                    'product_category_id': record_ids.get('sgs.product.category_id',
                                                          application.product_category_id.id),
                }
                if data.get('service') in ('ecas', 'eqm'):
                    update_values['service_type'] = data['service']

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
                existing_product_ids = application.product_ids.ids

                for product in products:
                    for key, value in product.items():
                        temp_product[key] = value
                        if len(temp_product) == 7:  # Assuming each product has 6 details
                            product_list.append(temp_product)
                            temp_product = {}


                for product in product_list:
                    sl_no = product.get('slno')  # Get the slno if provided

                    if sl_no:
                        existing_line = application.product_ids.filtered(lambda p: p.sl_no == int(sl_no))

                        if existing_line:

                            test_report_date_str = product.get('testreportdate', '')
                            if test_report_date_str:
                                try:
                                    test_report_date = datetime.strptime(test_report_date_str, '%d-%m-%Y').strftime(
                                        '%Y-%m-%d')
                                except ValueError:
                                    test_report_date = existing_line.test_report_date
                            else:
                                test_report_date = existing_line.test_report_date

                            existing_line.write({
                                'name': product.get('product') or existing_line.name,
                                'brand_name': product.get('brand') or existing_line.brand_name,
                                'model_no': product.get('modelno') or existing_line.model_no,
                                'test_report_date': test_report_date,
                                'test_report': product.get('testreport') or existing_line.test_report,
                                'factory': product.get('factory') or existing_line.factory
                            })
                            product_ids.append(existing_line.id)

                        else:
                            continue
                    else:
                        continue

                all_product_ids = existing_product_ids + product_ids

                application.write({'product_ids': [(6, 0, all_product_ids)]})

        # application = request.env['sgs.application'].browse(int(kwargs.get('application')))
        # application.sudo().write({
        #     'description': kwargs.get('description')
        # })
        return request.render('kg_sgs_application.thank_you_template')