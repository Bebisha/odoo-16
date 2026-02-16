import logging
from collections import defaultdict
from uuid import uuid4
from odoo.exceptions import UserError
from odoo.http import request, Controller, route
from odoo import http
from datetime import datetime, date, timedelta

# Initialize logger
_logger = logging.getLogger(__name__)


class ImportApplicationController(http.Controller):

    @http.route('/import/create/application', type='http', auth='user', website=True)
    def import_applications(self, **kwargs):
        partners = request.env['res.partner'].sudo().search([
            ('is_company', '=', True),
            ('company_id', '=', request.env.user.company_id.id)
        ])
        user = request.env.user
        user_product_categories = user.sudo().product_category_ids
        prod_category = request.env['sgs.product.category'].sudo().search([
            ('company_id', '=', request.env.user.company_id.id),
            ('id', 'in', user_product_categories.ids)
        ])

        # prod_category = request.env['sgs.product.category'].sudo().search(
        #     [('company_id', '=', request.env.user.company_id.id)])
        regulation = request.env['sgs.regulation'].sudo().search(
            [('company_id', '=', request.env.user.company_id.id)])
        sub_category = request.env['sgs.sub.category'].sudo().search(
            [('company_id', '=', request.env.user.company_id.id)])
        section = request.env['sgs.section'].sudo().search([('company_id', '=', request.env.user.company_id.id)])

        values = {
            'partners': partners,
            'prod_categories': prod_category,
            'sub_categories': sub_category,
            'sections': section,
            'regulations': regulation,
        }

        return request.render('kg_sgs_application.template_import_application', values)

    @http.route('/import/create/application/form', type='http', auth='public', website=True)
    def import_application_form(self, **kwargs):
        partner_name = kwargs.get('partner_import')
        attention_ids = request.httprequest.form.getlist('attention_import')
        attention_ids = [int(id) for id in attention_ids]

        service_type = kwargs.get('service_type_import', '').lower()
        section_name = kwargs.get('section_import')
        regulation = kwargs.get('regulation_import')
        prod_category_name = kwargs.get('pro_cate_import')
        sub_category_name = kwargs.get('sub_cate_import')
        limit = int(kwargs.get('limit', 0))

        if service_type not in ['eqm', 'ecas']:
            raise UserError("Service type must be EQM or ECAS.")

        partner = request.env['res.partner'].browse(int(partner_name))
        section = request.env['sgs.section'].browse(int(section_name))
        prod_category = request.env['sgs.product.category'].browse(int(prod_category_name))
        sub_category = request.env['sgs.sub.category'].browse(int(sub_category_name))
        regulation = request.env['sgs.regulation'].browse(int(regulation))

        product_keys = [key for key in kwargs.keys() if key.startswith('product_')]
        product_data = []

        for key in product_keys:
            index = key.split('_')[1]
            product_info = {
                'product': kwargs.get(f'product_{index}', ''),
                'brand': kwargs.get(f'brand_{index}', ''),
                'modelno': kwargs.get(f'modelno_{index}', ''),
                'testreportdate': kwargs.get(f'testreportdate_{index}', ''),
                'testreport': kwargs.get(f'testreport_{index}', ''),
                'factory': kwargs.get(f'factory_{index}', ''),
                'standard': kwargs.get(f'standards_{index}', ''),
                'dimension': kwargs.get(f'dimension_{index}', ''),
                'barcode': kwargs.get(f'barcode_{index}', ''),
                'country': kwargs.get(f'country_{index}', ''),
            }
            product_data.append(product_info)

        grouped_products = defaultdict(list)
        for product in product_data:
            grouped_products[product['country']].append(product)

        batch_id = str(uuid4())
        sequence_code = f"sgs.portal.{service_type.lower()}"
        sequence_number = request.env['ir.sequence'].sudo().next_by_code(sequence_code)
        current_date = datetime.now()
        month_year = current_date.strftime('%m-%y')
        service_type_1 = 'EQM' if service_type == 'eqm' else 'ECAS'
        sequence = f"SGS-{service_type_1}-{month_year}-{sequence_number}"

        counter = 1
        created_application_names = ""
        for country, products in grouped_products.items():
            for i in range(0, len(products), limit):
                product_chunk = products[i:i + limit]
                product_ids = []

                for product in product_chunk:
                    country_id = request.env['res.country'].sudo().search([('name', '=', country)],
                                                                          limit=1) if country else False
                    standard_id = request.env['sgs.standard'].sudo().search(
                        [('name', '=', product.get('standard', ''))], limit=1)

                    test_report_date = None
                    test_report_date_value = product.get('testreportdate')
                    if test_report_date_value:
                        try:
                            if test_report_date_value.isdigit():
                                test_report_date_value = int(test_report_date_value)
                                base_date = date(1899, 12, 30)
                                test_report_date = base_date + timedelta(days=test_report_date_value)
                            else:
                                test_report_date = datetime.strptime(test_report_date_value, '%d-%m-%Y').date()
                        except (ValueError, TypeError) as e:
                            raise ValueError(f"Invalid 'testreportdate': {test_report_date_value}") from e

                    standard_names = product.get('standard', '')
                    standard_ids = []
                    if standard_names:
                        standard_names_list = [s.strip() for s in standard_names.split(',')]
                        for standard_name in standard_names_list:
                            standard_rec = request.env['sgs.standard'].sudo().search([('name', '=', standard_name)],
                                                                                     limit=1)
                            if standard_rec:
                                standard_ids.append(standard_rec.id)

                    product_id = request.env['sgs.product'].create({
                        'name': product.get('product', ''),
                        'brand_name': product.get('brand', ''),
                        'model_no': product.get('modelno', ''),
                        'test_report_date': test_report_date,
                        'test_report': product.get('testreport', ''),
                        'factory': product.get('factory', ''),
                        'dimension_size': product.get('dimension', ''),
                        'barcode': product.get('barcode', ''),
                        'country_id': country_id.id if country_id else False,
                        'standard_ids': [(6, 0, standard_ids)],
                    })

                    product_ids.append(product_id.id)

                application_name = f"{sequence}-{counter:03}"
                application = request.env['sgs.application'].create({
                    'name_bool': True,
                    'attention_ids': attention_ids,
                    'name': application_name,
                    'partner_id': partner.id,
                    'section_id': section.id,
                    'service_type': service_type,
                    'sub_category_id': sub_category.id,
                    'regulation_id': regulation.id,
                    'product_category_id': prod_category.id,
                    'batch_id': batch_id,
                    'product_ids': [(6, 0, product_ids)],
                })

                created_application_names += (", " if created_application_names else "") + application_name

                counter += 1


        return request.render('kg_sgs_application.thank_you_template', {
            'application_reference': created_application_names
        })



