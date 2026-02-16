import base64
import logging

# from numpy.distutils.from_template import template_re

from odoo.exceptions import UserError
from odoo.http import request, Controller, route
from odoo import http
import re

from datetime import datetime

class ImportApplicationController(http.Controller):

        @http.route('/import/create/application', type='http', auth='user', website=True)
        def import_applications(self, **kwargs):

            return request.render('kg_sgs_application.template_import_application')

        @http.route('/import/create/application/form', type='http', auth='public', website=True)
        def import_application_form(self, **kwargs):
            grouped_data = {}
            last_company_group = None


            fields_to_group = ['product', 'brand', 'modelno', 'testreportdate', 'testreport', 'factory']
            other_fields = ['section', 'service', 'customer','prodcategory','subcategory','payment']

            for key, value in kwargs.items():

                if key == 'document' or not key.startswith(
                        ('company', 'customer', 'service','prodcategory','subcategory', 'section', 'prod', 'sub','payment', *fields_to_group)):
                    continue

                if '_' in key:
                    base_key, group_id = key.split('_', 1)
                else:
                    base_key = key
                    group_id = None

                if base_key == 'company' and value:

                    grouped_data[group_id] = {
                        'company': value,
                        'products': [],
                        'section': '',
                        'service': '',
                        'customer': '' ,
                        'prodcategory': '' ,
                        'subcategory': '' ,
                        'payment': '',
                    }
                    last_company_group = grouped_data[group_id]

                elif base_key in fields_to_group:

                    field_info = {base_key: value}

                    if last_company_group:
                        last_company_group['products'].append(field_info)

                elif base_key in other_fields:

                    if group_id not in grouped_data:

                        grouped_data[group_id] = {
                            'company': '',
                            'products': [],
                            'section': '',
                            'service': '',
                            'customer': '' ,
                            'prodcategory': '' ,
                            'subcategory': '' ,
                            'payment': '',
                        }
                    if last_company_group:
                        grouped_data[group_id][base_key] = value
                    else:

                        grouped_data[group_id][base_key] = value

            cleaned_grouped_data = {}

            for group_id, data in grouped_data.items():
                cleaned_grouped_data[group_id] = {
                    'company': data['company'],
                    'section': data['section'],
                    'service': data['service'],
                    'customer': data['customer'],
                    'products': data['products'],
                    'subcategory': data['subcategory'],
                    'prodcategory': data['prodcategory'],
                    'payment': data['payment'],
                }


            filtered_grouped_data = {key: value for key, value in cleaned_grouped_data.items() if value['customer']}
            sequence = request.env['ir.sequence'].next_by_code('sgs.portal.app')
            counter=1
            limit = kwargs.get('limit')

            for company_id, data in filtered_grouped_data.items():
                partner = request.env['res.partner'].search([('name', '=', data['company'])])
                if not partner:
                    partner = request.env['res.partner'].sudo().create({'name': data['company']})

                section = request.env['sgs.section'].search([('name', '=', data['section'])])
                if not section:
                    section = request.env['sgs.section'].sudo().create({'name': data['section']})

                subcategory = request.env['sgs.sub.category'].sudo().search([('name', '=', data['subcategory'])])
                if not subcategory:
                    subcategory = request.env['sgs.sub.category'].sudo().create({'name': data['subcategory']})

                prodcategory = request.env['sgs.product.category'].search([('name', '=', data['prodcategory'])])
                if not prodcategory:
                    prodcategory = request.env['sgs.product.category'].sudo().create({'name': data['prodcategory']})

                customer_names = data['customer'].split(',')
                customers = []

                for customer_name in customer_names:
                    customer_name = customer_name.strip()
                    customer = request.env['res.partner'].search([('name', '=', customer_name)], limit=1)

                    if not customer:
                        customer = request.env['res.partner'].sudo().create({'name': customer_name})

                    customers.append(customer.id)

                if data['service'].lower() not in ['eqm', 'ecas']:
                    raise UserError('Service type is not EQM or ECAS. Please check your input.')

                products = data['products']
                product_list = []
                temp_product = {}

                for product in products:
                    for key, value in product.items():
                        temp_product[key] = value
                        if len(temp_product) == 6:  # Assuming each product has 6 details
                            product_list.append(temp_product)
                            temp_product = {}

                product_limit = int(limit) if limit else len(product_list)  # Set the limit if not provided
                total_products = len(product_list)
                product_counter = 0
                while product_counter < total_products:
                    application_name = f"{sequence}-{counter:03}"
                    application = request.env['sgs.application'].create({
                        'name_bool': True,
                        'name': application_name,
                        'partner_id': partner.id,
                        'section_id': section.id,
                        'service_type': data['service'],
                        'sub_category_id': subcategory.id,
                        'product_category_id': prodcategory.id,
                        'attention_ids': [(6, 0, customers)],
                    })
                    counter += 1

                    products_for_application = product_list[product_counter:product_counter + product_limit]
                    product_ids = []
                    for product in products_for_application:
                        test_report_date_str = product.get('testreportdate',
                                                           '11-01-2001')
                        if test_report_date_str:
                            try:
                                test_report_date = datetime.strptime(test_report_date_str, '%d-%m-%Y').strftime(
                                    '%Y-%m-%d')
                            except ValueError:
                                raise ValueError(f"Invalid date format for 'testreportdate': {test_report_date_str}")
                        else:
                            test_report_date = '2001-01-11'

                        product_id = request.env['sgs.product'].create({
                            'name': product.get('product', ''),
                            'brand_name': product.get('brand', ''),
                            'model_no': product.get('modelno', ''),
                            'test_report_date':test_report_date,
                            'test_report': product.get('testreport', ''),
                            'factory': product.get('factory', ''),
                        })
                        product_ids.append(product_id.id)

                    application.write({'product_ids': [(6, 0, product_ids)]})
                    if data['payment']:
                        if data['payment'] in ['credit','no credit']:
                            application.sudo().write({
                                'state':'payment_done'
                            })

                    product_counter += product_limit

                    if product_counter < total_products and product_counter % product_limit == 0:
                        sequence = request.env['ir.sequence'].next_by_code('sgs.portal.app')

            return request.render('kg_sgs_application.thank_you_template')
