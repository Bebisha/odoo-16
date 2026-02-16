# -*- coding: utf-8 -*-
import json
import os
import io
from urllib.parse import urlencode

from PIL import Image
import base64
from io import BytesIO
import binascii

from odoo.addons.test_convert.tests.test_env import record
from odoo.exceptions import ValidationError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.tools.mimetypes import guess_mimetype

from odoo import http, fields
from odoo.http import request, Response
import datetime
from datetime import date, timedelta, time, date, datetime
import mimetypes

from odoo.tools.safe_eval import pytz
import logging

_logger = logging.getLogger(__name__)


class MemberRegistrationForm(http.Controller):
    def _create_attachment(self, file, res_id):
        if not file:
            return False
        Attachment = request.env['ir.attachment'].sudo()
        attachment_id = Attachment.create({
            'name': request.env.user.name,
            'name': request.env.user.name,
            'type': 'binary',
            'datas': (file.read()),
            'res_model': res_id._name,
            'res_id': res_id.id
        })
        return attachment_id.datas

    @http.route('/referal/form', type='http', auth="public", website=True)
    def download_document(self):
        company_id = request.env.user.company_id.id
        company = request.env['res.company'].browse(company_id)
        if company.document:
            document_data = base64.b64decode(company.document)
            document_bytes_io = io.BytesIO(document_data)
            content_type = 'application/octet-stream'
            response = request.make_response(
                document_bytes_io.getvalue(),
                headers=[
                    ('Content-Disposition', 'attachment; filename=%s' % 'Referal Form.pdf'),
                    ('Content-Type', content_type),
                ]
            )
            return response

        else:

            return request.render("kg_membership.tmp_referal_form_not_found", {})

    @http.route('/affiliation/request', type='http', auth="user", website=True)
    def affiliation_request(self):
        if request.env.user:
            user = request.env.user.partner_id.id
            if request.env.user.has_group('base.group_system'):
                partner = request.env['res.partner'].sudo().search([('free_member', '=', True)])
            else:
                partner = request.env['res.partner'].sudo().browse(user)
            if request.env.user.partner_id.membership_validity:
                if request.env.user.partner_id.membership_validity < fields.Date.today():
                    warning_message = 'Your membership has expired. Please renew your membership to continue.'
                    return request.render('kg_booking_portal.court_renewal_no', {'warning_message': warning_message})
            values = {}
            countries = request.env['res.country.kg'].sudo().search([])
            cities = request.env['res.city.kg'].sudo().search([])
            values.update({
                'partners': partner,
                'countries': countries,
                'cities': cities,
            })
            return request.render("kg_membership.website_affiliation_request", values)

        else:
            return request.redirect('/web/login')


    # @http.route('/shop/product_enquiry/submit', type='http', auth="public", methods=['POST'], website=True)
    # def product_enquiry_submit(self, **kwargs):
    #     """ Sending email for product enquiry """
    #     product_id, name, email, phone, message = map(kwargs.get, ['product_id', 'name', 'email', 'phone', 'message'])
    #     product = request.env['product.template'].sudo().browse(int(product_id))
    #     enquiry = request.env['product.enquiry'].sudo().create({
    #         'product_id': product.id,
    #         'name': name,
    #         'email': email,
    #         'phone': phone,
    #         'message': message,
    #     })
    #     if enquiry:
    @http.route(['/affiliation/request/submit'], type='http', auth="public", website=True)
    def affiliation_request_submit(self, **kw):
        print(kw,'haiii')
        existing_record = request.env['affiliation.request'].sudo().search([
            ('membership_no', '=', kw.get('membership_no')),
            ('start_date', '=', kw.get('date_begin')),
            ('end_date', '=', kw.get('date_end')),
            ('country_id', '=', int(kw.get('country_id')) if kw.get('country_id') is not None else None),
            ('state_id', '=', int(kw.get('state_id_kg')) if kw.get('state_id_kg') is not None else None),
            ('club_id', '=', int(kw.get('club_id')) if kw.get('club_id') is not None else None),
            ('city_id', '=', int(kw.get('city_id')) if kw.get('city_id') is not None else None),
        ])
        # If a similar record exists, return a message indicating it's already submitted
        if existing_record:
            return request.render("kg_membership.affiliation_request_submit_duplicate",
                                  {'ref_id': existing_record.name, })
        else:
            values = {
                'partner_id': kw.get('partner_id'),
                'membership_no': kw.get('membership_no'),
                'start_date': kw.get('date_begin'),
                'end_date': kw.get('date_end'),
                'country_id': kw.get('country_id'),
                'state_id': kw.get('state_id_kg'),
                'club_id': kw.get('club_id'),
                'city_id': kw.get('city_id'),

            }
            error_message = None

            affiliations = request.env['affiliation.request'].sudo().search([
                ('partner_id', '=', int(kw.get('partner_id')) if kw.get('partner_id') is not None else None),
                ('city_id', '=', int(kw.get('city_id')) if kw.get('city_id') is not None else None),
                '|', '|', '|',
                '&', ('start_date', '>=', kw.get('date_begin')), ('start_date', '<=', kw.get('date_end')),
                '&', ('end_date', '>=', kw.get('date_begin')), ('end_date', '<=', kw.get('date_end')),
                '&', ('start_date', '<=', kw.get('date_begin')), ('end_date', '>=', kw.get('date_end')),
                '&', ('start_date', '>=', kw.get('date_begin')), ('end_date', '<=', kw.get('date_end')),
            ])

            if len(affiliations) >= 2:
                error_message = 'Affiliation already created in same City Twice'
                print("\n######################################............\n", error_message)
                return request.redirect('/affiliation/request?' + urlencode({'error_message': error_message}))                # return request.render('kg_membership.website_affiliation_request', {
                #     'error_message': error_message,
                # })


            else:
                ar_id = request.env['affiliation.request'].sudo().create(values)
                return request.render("kg_membership.affiliation_request_submit", {'ref_id': ar_id.name, })

    @http.route(['/registration/form'], type='http', auth="public", website=True)
    def member_registration_form(self, **kw):
        _logger.info('<<<<<<<<<<<<<<<<<<<<<<<<<<Member Registration Data>>>>>>>>>>>>>>>>>>>>>>>> %s' % kw)
        if kw.get('reg_id') and kw.get('dependent_id'):
            reg_obj = request.env['member.registration'].sudo().browse(int(kw['reg_id']))
            dep_obj = request.env['member.registration.line'].sudo().browse(int(kw['dependent_id']))
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])
            return request.render("kg_membership.tmp_member_registration_form_edit", {'category': category,
                                                                                      'countries': country,
                                                                                      'country_id': country_id,
                                                                                      'states': states,
                                                                                      'professions': profession,
                                                                                      'occupations': occupation,
                                                                                      'documents': documents,
                                                                                      'industries': industries,
                                                                                      'employers': employers,
                                                                                      'religions': religions,
                                                                                      'reg_id': reg_obj,
                                                                                      'dependent_id': dep_obj,
                                                                                      'page': kw.get('page'),
                                                                                      'designation_id': designation_id,

                                                                                      })
        elif kw.get('reg_id') and kw.get('spouse_id'):
            reg_obj = request.env['member.registration'].sudo().browse(int(kw['reg_id']))
            spouse_obj = request.env['member.registration.line'].sudo().browse(int(kw['spouse_id']))
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])
            return request.render("kg_membership.tmp_member_registration_form_edit", {'category': category,
                                                                                      'countries': country,
                                                                                      'country_id': country_id,
                                                                                      'states': states,
                                                                                      'professions': profession,
                                                                                      'occupations': occupation,
                                                                                      'documents': documents,
                                                                                      'industries': industries,
                                                                                      'employers': employers,
                                                                                      'religions': religions,
                                                                                      'reg_id': reg_obj,
                                                                                      'dependent_id': spouse_obj,
                                                                                      'page': kw.get('page'),
                                                                                      'designation_id': designation_id,

                                                                                      })
        elif kw.get('reg_id'):
            reg_obj = request.env['member.registration'].sudo().browse(int(kw['reg_id']))
            # spouse_obj = request.env['member.registration.line'].sudo().browse(int(kw['spouse_id']))
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])
            return request.render("kg_membership.tmp_member_registration_form_edit", {'category': category,
                                                                                      'countries': country,
                                                                                      'country_id': country_id,
                                                                                      'states': states,
                                                                                      'professions': profession,
                                                                                      'occupations': occupation,
                                                                                      'documents': documents,
                                                                                      'industries': industries,
                                                                                      'employers': employers,
                                                                                      'religions': religions,
                                                                                      'reg_id': reg_obj,
                                                                                      'page': kw.get('page'),
                                                                                      'designation_id': designation_id,

                                                                                      })




        else:
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])
            return request.render("kg_membership.tmp_member_registration_form", {'category': category,
                                                                                 'countries': country,
                                                                                 'country_id': country_id,
                                                                                 'states': states,
                                                                                 'professions': profession,
                                                                                 'occupations': occupation,
                                                                                 'documents': documents,
                                                                                 'industries': industries,
                                                                                 'employers': employers,
                                                                                 'religions': religions,
                                                                                 'designation_id': designation_id,
                                                                                 })

    @http.route(['/spouse/registration/form'], type='http', auth="public", website=True)
    def spouse_registration_form(self, **kw):
        if kw.get('parent_id'):
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])

            parent_id = int(kw.get('parent_id'))
            parent_obj = request.env['member.registration'].sudo().browse(int(kw['parent_id']))

            return request.render("kg_membership.tmp_member_spouse_registration_form", {'category': category,
                                                                                        'countries': country,
                                                                                        'country_id': country_id,
                                                                                        'states': states,
                                                                                        'professions': profession,
                                                                                        'occupations': occupation,
                                                                                        'documents': documents,
                                                                                        'industries': industries,
                                                                                        'employers': employers,
                                                                                        'religions': religions,
                                                                                        'designation_id': designation_id,
                                                                                        'parent_id': parent_obj,
                                                                                        })


        else:
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            country_id = request.env['res.country'].sudo().search([('name', '=', 'United Arab Emirates')], limit=1)
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])
            employers = request.env['member.employer'].sudo().search([])
            religions = request.env['member.religion'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])

            spouse_obj = request.env['member.registration.line'].sudo().browse(int(kw['spouse_id']))

            return request.render("kg_membership.tmp_member_spouse_registration_form_edit", {'category': category,
                                                                                             'countries': country,
                                                                                             'country_id': country_id,
                                                                                             'states': states,
                                                                                             'professions': profession,
                                                                                             'occupations': occupation,
                                                                                             'documents': documents,
                                                                                             'industries': industries,
                                                                                             'employers': employers,
                                                                                             'religions': religions,
                                                                                             'designation_id': designation_id,
                                                                                             'parent_id': spouse_obj.registration_id,
                                                                                             'spouse_id': spouse_obj,
                                                                                             })

    @http.route(['/Membership_Registration/create/submit'], type='json', auth='public', website=False, csrf=False,
                Methods=['POST'])
    def membership_registration_create_submit_form(self, **kw):
        _logger.info('<<<<<<<<<<<<<<<<<<<<<<<<<<Member Registration Create Data>>>>>>>>>>>>>>>>>>>>>>>> %s' % kw)

        doc_lines = []
        if kw.get('photo'):
            base64_string = kw.get('photo')
        for j in kw['doc_vals']:
            if j['document_type']:
                attachment = request.env['ir.attachment'].sudo().create({
                    'name': j['name'],
                    'type': 'binary',
                    'res_model': 'member.registration.doc.line',
                    'datas': j['documents_file'],
                    'mimetype': j['type'],
                })
                doc_lines.append((0, 0, {
                    # 'documents_name': j['document_name'],
                    'document_type': int(j['document_type']),
                    'documents_ids': attachment.ids,
                }))

        state = request.env['res.country.state'].sudo().search([('name', '=', str(kw['state_id']))], limit=1)
        registration_id = request.env['member.registration'].sudo().create({'member_name': kw['member_name'],
                                                                            'surname': kw['surname'],
                                                                            'street': kw['street'],
                                                                            # 'street2': kw['street2'],
                                                                            'city': kw['city'],
                                                                            'state_id': state.id,
                                                                            'zip': kw['zip'],
                                                                            'country_id': int(kw['country_id']),
                                                                            'membership_type': int(
                                                                                kw['membership_type']) if kw.get(
                                                                                'membership_type') else False,
                                                                            'country_code': kw['country_code'],
                                                                            'tel_no': kw['tel_no'],
                                                                            'whatsapp_no': kw['whatsapp_no'],
                                                                            'email': kw['email'],
                                                                            # 'nationality': int(kw['nationality']),
                                                                            'gender': kw['gender'],
                                                                            'marital_status': kw['marital_status'],
                                                                            'dob': kw['dob'],
                                                                            'occupation_id': int(kw['occupation_id']),
                                                                            'professions': int(kw['professions']),
                                                                            'employed_with': kw['employed_with'],
                                                                            # 'employer_id': int(kw['employer_id']),
                                                                            'kg_industry_id': int(kw['kg_industry_id']),
                                                                            'designation_id': int(kw['designation_id']),
                                                                            # 'designation': kw['designation'],
                                                                            'passport_no': kw['passport_no'],
                                                                            'passport_validity': kw[
                                                                                'passport_validity'],
                                                                            'visa_validity': kw['visa_validity'],
                                                                            'emirates_id': kw['emirates_id'],
                                                                            'residence': kw['residence'],
                                                                            'residence_location': kw[
                                                                                'residence_location'],
                                                                            'religion_id': int(kw['religion_id']),
                                                                            'photo': base64_string,
                                                                            # 'line_ids': project_lines,
                                                                            'doc_line_ids': doc_lines
                                                                            })

        return registration_id.id

    @http.route('/get-states', type='http', auth="public", website=True)
    def get_states(self, **kw):
        country = kw.get('country')
        if country:
            member_country = request.env['res.country.state'].sudo().search([('country_id', '=', int(country))])
            mem_country = [countri.name for countri in member_country]
            return json.dumps(mem_country)
        return json.dumps([])

    @http.route(['/member/depend/form'], type='http', methods=['POST', 'GET'], auth="public", website=True)
    def dependent_registration_form(self, **post):
        if post.get('dependent_id'):
            dep_obj = request.env['member.registration.line'].sudo().browse(int(post['dependent_id']))
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            designations = request.env['hr.job'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])

            employers = request.env['member.employer'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])

            return request.render("kg_membership.dependent_member_edit_template", {'category': category,
                                                                                   'countries': country,
                                                                                   'states': states,
                                                                                   'professions': profession,
                                                                                   'occupations': occupation,
                                                                                   'documents': documents,
                                                                                   'designations': designations,
                                                                                   'designation_id': designation_id,
                                                                                   'employers': employers,
                                                                                   'industries': industries,
                                                                                   'dependent_id': dep_obj
                                                                                   })

        else:
            registration_id = int(post.get('registration_id'))
            is_agree = post.get('is_agree')
            is_parent = post.get('is_parents')
            is_agree_spouse = post.get('is_agree_spouse')
            reg_obj = request.env['member.registration'].sudo().browse(registration_id)

            if is_agree or is_parent or is_agree_spouse:
                category = request.env['member.category'].sudo().search(
                    [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
                country = request.env['res.country'].sudo().search([])
                states = request.env['res.country.state'].sudo().search([])
                profession = request.env['member.profession'].sudo().search([])
                occupation = request.env['member.occupation'].sudo().search([])
                documents = request.env['kg.document.types'].sudo().search([])
                designations = request.env['hr.job'].sudo().search([])
                designation_id = request.env['job.designation'].sudo().search([])

                employers = request.env['member.employer'].sudo().search([])
                industries = request.env['member.industry'].sudo().search([])

                return request.render("kg_membership.dependent_member_adding_template", {'category': category,
                                                                                         'countries': country,
                                                                                         'states': states,
                                                                                         'professions': profession,
                                                                                         'occupations': occupation,
                                                                                         'documents': documents,
                                                                                         'designations': designations,
                                                                                         'designation_id': designation_id,
                                                                                         'employers': employers,
                                                                                         'industries': industries,
                                                                                         'registration_id': reg_obj})

            else:
                return request.render("kg_membership.tmp_member_registration_submit", {'registration_id': reg_obj.name})

    @http.route(['/member/depend/update'], type='http', methods=['POST', 'GET'], auth="public", website=True)
    def member_registration_depend_form_update(self, **post):
        is_parent = post.get('is_parents')
        is_agree_spouse = post.get('is_agree_spouse')
        dep_id = request.env['member.registration.line'].sudo().browse(int(post['dependent_id']))
        dep_id.update({
            'image': base64.b64encode(post.get('photo').read()),
            'firstname': post.get('member_name'),
            'tel_no': post.get('tel_no'),
            'country_code': post.get('country_code'),
            'whatsapp_no': post.get('whatsapp_no'),
            'dob': post.get('dob'),
            'gender': post.get('gender'),
            'emirates_id': post.get('emirates_id'),
            'occupation_id': int(post.get('occupation_id')),
            'profession_id': int(post.get('professions')),
            'designation_id': int(post.get('kg_designation_id')),
            'employed_with': post.get('employed_with'),
            'designation': post.get('designation'),
            'kg_industry_id': int(post.get('industry')),
            'marital_status': post.get('marital_status'),
            'passport_validity': post.get('passport_validity'),
            'passport_no': post.get('passport_no'),
            'visa_validity': post.get('visa_validity'),
            'sur_name': post.get('surname'),
            'dependent_type': post.get('dependent_type'),

        })
        if post.get('is_agree') or is_parent or is_agree_spouse:
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            designations = request.env['hr.job'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])

            employers = request.env['member.employer'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])

            return request.render("kg_membership.dependent_member_adding_template", {'category': category,
                                                                                     'countries': country,
                                                                                     'states': states,
                                                                                     'professions': profession,
                                                                                     'occupations': occupation,
                                                                                     'documents': documents,
                                                                                     'designations': designations,
                                                                                     'designation_id': designation_id,
                                                                                     'employers': employers,
                                                                                     'industries': industries,
                                                                                     'registration_id': dep_id.registration_id})
        else:
            return request.render("kg_membership.tmp_member_registration_submit",
                                  {'registration_id': dep_id.registration_id.name})

    @http.route(['/Spouse_Registration/create/submit'], type='json', auth='public', website=False, csrf=False,
                Methods=['POST'])
    def spouse_registration_create_submit_form(self, **kw):
        if kw.get('photo'):
            photo = kw.get('photo')
        doc_lines = []
        for j in kw['dep_doc_vals']:
            if j['document_type']:
                attachment = request.env['ir.attachment'].sudo().create({
                    'name': j['name'],
                    'type': 'binary',
                    'res_model': 'member.registration.doc.line',
                    'datas': j['documents_file'],
                    'mimetype': j['type'],
                })
                doc_lines.append((0, 0, {
                    # 'documents_name': j['document_name'],
                    'document_type': int(j['document_type']),
                    'documents_ids': attachment.ids,
                }))

        registration_id = request.env['member.registration'].sudo().browse(int(kw['parent_id']))
        registration_line_id = request.env['member.registration.line'].sudo().create({
            'firstname': kw['member_name'],
            'image': photo,
            'tel_no': kw['tel_no'],
            'country_code': kw['country_code'],
            'whatsapp_no': kw['whatsapp_no'],
            'dob': kw['dob'],
            'gender': kw['gender'],
            'email': kw['email'],
            'emirates_id': kw['emirates_id'],
            'occupation_id': kw['occupation_id'],
            'profession_id': kw['professions'],
            'employed_with': kw['employed_with'],
            # 'designation': kw['designation'],
            'kg_industry_id': kw['kg_industry_id'],
            'designation_id': kw['designation_id'],
            'marital_status': kw['marital_status'],
            'passport_validity': kw['passport_validity'],
            'passport_no': kw['passport_no'],
            'visa_validity': kw['visa_validity'],
            'sur_name': kw['surname'],
            'dependent_type': 'wife' if kw['gender'] == 'female' else 'husband',
            'registration_id': int(registration_id.id),
            'doc_line_ids': doc_lines,
            # 'is_spouse': True
        })

        return registration_id.id

    @http.route(['/member/spouse/update'], type='http', methods=['POST', 'GET'], auth="public", website=True)
    def member_registration_spouse_form_update(self, **post):
        is_parent = post.get('is_parents')
        is_agree_spouse = post.get('is_agree_spouse')
        spouse_id = request.env['member.registration.line'].sudo().browse(int(post['spouse_id']))
        spouse_id.update({
            'image': base64.b64encode(post.get('photo').read()),
            'firstname': post.get('member_name'),
            'tel_no': post.get('tel_no'),
            'country_code': post.get('country_code'),
            'whatsapp_no': post.get('whatsapp_no'),
            'dob': post.get('dob'),
            'gender': post.get('gender'),
            'emirates_id': post.get('emirates_id'),
            'occupation_id': int(post.get('occupation_id')),
            'profession_id': int(post.get('professions')),
            'employed_with': post.get('employed_with'),
            'designation': post.get('designation'),
            'kg_industry_id': int(post.get('kg_industry_id')),
            'designation_id': int(post.get('kg_designation_id')),
            'marital_status': post.get('marital_status_spouse'),
            'passport_validity': post.get('passport_validity'),
            'passport_no': post.get('passport_no'),
            'visa_validity': post.get('visa_validity'),
            'sur_name': post.get('surname'),
            'dependent_type': 'wife' if post.get('gender') == 'female' else 'husband',

        })
        if post.get('is_agree') or is_parent:
            category = request.env['member.category'].sudo().search(
                [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
            country = request.env['res.country'].sudo().search([])
            states = request.env['res.country.state'].sudo().search([])
            profession = request.env['member.profession'].sudo().search([])
            occupation = request.env['member.occupation'].sudo().search([])
            documents = request.env['kg.document.types'].sudo().search([])
            designations = request.env['hr.job'].sudo().search([])
            designation_id = request.env['job.designation'].sudo().search([])

            employers = request.env['member.employer'].sudo().search([])
            industries = request.env['member.industry'].sudo().search([])

            return request.render("kg_membership.dependent_member_adding_template", {'category': category,
                                                                                     'countries': country,
                                                                                     'states': states,
                                                                                     'professions': profession,
                                                                                     'occupations': occupation,
                                                                                     'documents': documents,
                                                                                     'designations': designations,
                                                                                     'designation_id': designation_id,
                                                                                     'employers': employers,
                                                                                     'industries': industries,
                                                                                     'registration_id': spouse_id.registration_id})
        else:
            return request.render("kg_membership.tmp_member_registration_submit",
                                  {'registration_id': spouse_id.registration_id.name})

    @http.route(['/Dependent_Registration/create/submit'], type='json', auth='public', website=False, csrf=False,
                Methods=['POST', 'GET'])
    def dependent_registration_create_submit_form(self, **kw):
        if kw.get('photo'):
            photo = kw.get('photo')
        doc_lines = []
        for j in kw['dep_doc_vals']:
            if j['document_type']:
                attachment = request.env['ir.attachment'].sudo().create({
                    'name': j['name'],
                    'type': 'binary',
                    'res_model': 'member.registration.doc.line',
                    'datas': j['documents_file'],
                    'mimetype': j['type'],
                })
                doc_lines.append((0, 0, {
                    # 'documents_name': j['document_name'],
                    'document_type': int(j['document_type']),
                    'documents_ids': attachment.ids,
                }))

        registration_id = request.env['member.registration'].sudo().browse(int(kw['registration_no']))
        registration_line_id = request.env['member.registration.line'].sudo().create({
            'firstname': kw['member_name'],
            'image': photo,
            'tel_no': kw['tel_no'],
            'country_code': kw['country_code'],
            'whatsapp_no': kw['whatsapp_no'],
            'dob': kw['dob'],
            'gender': kw['gender'],
            'emirates_id': kw['emirates_id'],
            'occupation_id': kw['occupation_id'],
            'profession_id': kw['professions'],
            'employed_with': kw['employed_with'],
            # 'designation': kw['designation'],
            'kg_industry_id': kw['kg_industry_id'],
            'designation_id': kw['designation_id'],
            'marital_status': kw['marital_status'],
            'passport_validity': kw['passport_validity'],
            'passport_no': kw['passport_no'],
            'visa_validity': kw['visa_validity'],
            'sur_name': kw['surname'],
            'dependent_type': kw['dependent_type'],
            'registration_id': int(registration_id.id),
            'doc_line_ids': doc_lines,
            # 'is_spouse': True
        })

        return registration_id.id

    @http.route(['/registration/form/update'], type='http', methods=['POST', 'GET'], auth="public", website=True)
    def member_registration_form_update(self, **post):
        reg_id = request.env['member.registration'].sudo().browse(int(post['reg_id']))
        state = request.env['res.country.state'].sudo().search([('name', '=', str(post.get('state_id')))], limit=1)

        reg_id.update({
            'photo': base64.b64encode(post.get('photo').read()),
            'member_name': post.get('member_name'),
            'street': post.get('street'),
            'city': post.get('city'),
            'state_id': state.id,
            'zip': post.get('zip'),
            'country_id': int(post.get('country_id')),
            'tel_no': post.get('tel_no'),
            'country_code': post.get('country_code'),
            'whatsapp_no': post.get('whatsapp_no'),
            'email': post.get('email'),
            'dob': post.get('dob'),
            'gender': post.get('gender'),
            'occupation_id': int(post.get('occupation_id')),
            'designation_id': int(post.get('kg_designation_id')),
            'professions': int(post.get('professions')),
            'employed_with': post.get('employed_with'),
            # 'designation': post.get('designation'),
            'kg_industry_id': int(post.get('kg_industry_id')),
            'marital_status': post.get('marital_status'),
            'passport_validity': post.get('passport_validity'),
            'residence': post.get('residence'),
            'residence_location': post.get('residence_location'),
            'passport_no': post.get('passport_no'),
            'visa_validity': post.get('visa_validity'),
            'surname': post.get('surname'),
            'dependent_type': post.get('dependent_type'),

        })
        category = request.env['member.category'].sudo().search(
            [('name', 'not in', ('Absentee', 'Country', 'Members Child', 'Members Sibling'))])
        country = request.env['res.country'].sudo().search([])
        states = request.env['res.country.state'].sudo().search([])
        profession = request.env['member.profession'].sudo().search([])
        occupation = request.env['member.occupation'].sudo().search([])
        documents = request.env['kg.document.types'].sudo().search([])
        designations = request.env['hr.job'].sudo().search([])
        designation_id = request.env['job.designation'].sudo().search([])

        employers = request.env['member.employer'].sudo().search([])
        industries = request.env['member.industry'].sudo().search([])
        religions = request.env['member.religion'].sudo().search([])
        if post.get('page') == 'spouse':
            spouse_line = reg_id.line_ids.filtered(lambda x: x.dependent_type in ['husband', 'wife'])
            if spouse_line:
                return request.render("kg_membership.tmp_member_spouse_registration_form_edit", {'category': category,
                                                                                                 'countries': country,
                                                                                                 'states': states,
                                                                                                 'professions': profession,
                                                                                                 'occupations': occupation,
                                                                                                 'documents': documents,
                                                                                                 'designations': designations,
                                                                                                 'designation_id': designation_id,
                                                                                                 'employers': employers,
                                                                                                 'industries': industries,
                                                                                                 'religions': religions,
                                                                                                 'parent_id': reg_id,
                                                                                                 'page': 'spouse',
                                                                                                 'spouse_id': spouse_line})
            else:

                return request.render("kg_membership.tmp_member_spouse_registration_form", {'category': category,
                                                                                            'countries': country,
                                                                                            'states': states,
                                                                                            'professions': profession,
                                                                                            'occupations': occupation,
                                                                                            'documents': documents,
                                                                                            'designation_id': designation_id,
                                                                                            'employers': employers,
                                                                                            'industries': industries,
                                                                                            'religions': religions,
                                                                                            'registration_id': reg_id,
                                                                                            'page': 'spouse',
                                                                                            'parent_id': reg_id})
        elif post.get('page') == 'dependent':
            if post.get('dependent_id'):
                dep_obj = request.env['member.registration.line'].sudo().browse(int(post['dependent_id']))

                return request.render("kg_membership.dependent_member_edit_template", {'category': category,
                                                                                       'countries': country,
                                                                                       'states': states,
                                                                                       'professions': profession,
                                                                                       'occupations': occupation,
                                                                                       'documents': documents,
                                                                                       'designations': designations,
                                                                                       'designation_id': designation_id,
                                                                                       'employers': employers,
                                                                                       'industries': industries,
                                                                                       'religions': religions,
                                                                                       'registration_id': reg_id,
                                                                                       'page': post.get('page'),
                                                                                       'dependent_id': dep_obj,
                                                                                       'parent_id': reg_id})
            else:
                return request.render("kg_membership.dependent_member_adding_template", {'category': category,
                                                                                         'countries': country,
                                                                                         'states': states,
                                                                                         'professions': profession,
                                                                                         'occupations': occupation,
                                                                                         'documents': documents,
                                                                                         'designations': designations,
                                                                                         'designation_id': designation_id,
                                                                                         'employers': employers,
                                                                                         'industries': industries,
                                                                                         'religions': religions,
                                                                                         'registration_id': reg_id,
                                                                                         'page': post.get('page'),
                                                                                         'parent_id': reg_id})

        else:
            return request.render("kg_membership.tmp_member_registration_submit",
                                  {'registration_id': reg_id.name})

    @http.route('/Boolean-Check', type='json', methods=["POST"], auth='public')
    def get_boolean_field_values(self, **payload):
        data = json.loads(request.httprequest.data)
        document_type = int(data.get('document_type'))
        boolean_field_value = False

        if document_type:
            model = request.env['kg.document.types']
            record = model.sudo().browse(document_type)
            if record:
                boolean_field_value = record.is_mandatory

        return boolean_field_value

    @http.route('/Boolean-Final', type='json', auth='public')
    def process_data(self, doc_vals, **kwargs):

        try:
            for doc in doc_vals:
                pass

            return Response(json.dumps({'success': True}), content_type='application/json')

        except Exception as e:
            return Response(json.dumps({'success': False, 'error': str(e)}), content_type='application/json')


    @http.route(['/member_registration/form/submit'], type='http', auth="public", website=True)
    def member_registration_form_submit(self, **kw):
        registration = request.env['member.registration'].sudo().search([('id', '=', kw['reference'])])
        return request.render("kg_membership.tmp_member_registration_submit", {'registration_id': registration.name})


class MembershipCancellationForm(http.Controller):
    @http.route(['/member_cancel/form'], type='http', auth="user", website=True)
    def member_cancel_form(self, **kw):
        user = request.env.user.partner_id.id
        if request.env.user.has_group('base.group_system'):
            partner = request.env['res.partner'].sudo().search([('free_member', '=', True)])
        else:
            partner = request.env['res.partner'].sudo().browse(user)

        closing_reasons = request.env['closing.reasons'].sudo().search([])

        category = request.env['member.category'].sudo().search([])
        return request.render("kg_membership.tmp_cancellation_form", {'partners': partner,
                                                                      'category': category,
                                                                      'closing_reasons': closing_reasons,
                                                                      })

    @http.route(['/membercancel/create/submit'], type='json', auth='user', website=False, csrf=False,
                Methods=['POST'])
    # next controller with url for submitting data from the form#
    def member_cancel_create_form_submit(self, **kw):
        project_lines = []
        for i in kw['depend_members']:
            if i:
                project_lines.append((0, 0, {
                    'member_name': i['member_name'],
                    'sur_name': i['surname'],
                    'membership_num': i['membership_num'],
                    # 'dob': i['dob'],
                    # 'age': i['age'],
                    'dependent_type': i['dependent_type']
                }))
        cancelation_id = request.env['membership.cancellation'].sudo().create(
            {'partner_id': int(kw['partner_id_cancel']),
             'member_type': int(kw['category_id_cancel']),
             'membership_no': kw['membership_no'],
             'date_joined': kw['date_joined'],
             # 'date_expiry': kw['date_expiry'],
             'closing_date': kw['closing_date'],
             'closing_reason': int(kw['closing_reason']),
             'remarks': kw['remarks'],
             'line_ids': project_lines
             })
        return cancelation_id

        # return kw

    @http.route(['/membercancel/form/submit'], type='http', auth="user", website=True)
    def member_cancel_form_submit(self, **kw):
        # request.env['membership.cancellation'].sudo().create(kw)

        return request.render("kg_membership.tmp_cancel_form_submit", {})


class GuestRegistrationForm(http.Controller):
    @http.route(['/guest_registration/form'], type='http', auth="user", website=True)
    def guest_registration_form(self, **kw):
        member_renewal = request.env['res.partner'].sudo().search([])
        today = date.today()
        today_time = datetime.now() + timedelta(hours=4)
        formatted_datetime = today_time.strftime('%Y-%m-%d %H:%M:%S')

        start_of_today = datetime.combine(today, datetime.min.time())
        end_of_today = datetime.combine(today, datetime.max.time())
        event_halls = request.env['event.halls'].sudo().search([])

        reasons = request.env['event.event'].sudo().search(
            [('date_begin', '>=', start_of_today),
             ('date_begin', '<=', end_of_today), ('guest_event_type', '=', 'event')])
        halls = set()  # Using a set to ensure unique hall IDs

        # Iterate over the events to collect hall IDs
        for event in reasons:
            halls |= set(event.hall_id.ids)
        party_reasons = request.env['event.event'].sudo().search(
            [('date_begin', '>=', start_of_today),
             ('date_begin', '<=', end_of_today), ('guest_event_type', '=', 'party')])
        sports = request.env['sports.activity'].sudo().search([])
        values = {}
        values.update({'members': member_renewal,
                       'reasons': reasons,
                       'party_reasons': party_reasons,
                       # 'registration_date':formatted_datetime,
                       'sports': sports,
                       'halls': event_halls,
                       })
        return request.render("kg_membership.website_guest_registration", values)

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = request.env.user.tz or pytz.utc
        if request.env.user.tz:
            tz = pytz.timezone(user_tz)
        else:
            tz = user_tz
        return tz.localize(datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @http.route('/check/guestname', type='json', auth='public', methods=['POST'])
    def get_member_guest(self, **kw):
        data = json.loads(request.httprequest.data)
        num = data['num']
        if num:
            member_id = request.env['res.partner'].sudo().search([('membership_no', '=', num)])
            partner_id = request.env.user.partner_id
            user_is_admin = request.env.user.has_group('base.group_system')
            user_is_public = request.env.user.has_group('base.group_public')

            if user_is_admin or user_is_public or (member_id.id in partner_id.child_ids.ids or member_id.id == partner_id.id):

                if member_id:
                    return {
                        'member': member_id.id,
                        'member_name': member_id.name,
                    }

    @http.route('/check/eventmember', type='json', auth='public', methods=['POST'])
    def get_event_member(self, **kw):
        data = json.loads(request.httprequest.data)
        event = data['event']
        if event:
            event_id = request.env['event.event'].sudo().browse(int(event))
            if event_id:
                return {
                    'member': event_id.member_id.id,
                    'member_name': event_id.member_id.name,
                    'num': event_id.member_id.membership_no,
                    'halls': event_id.hall_id,
                    'halls_name': [hall_id.name for hall_id in event_id.hall_id],
                }

    @http.route('/check/partymember', type='json', auth='public', methods=['POST'])
    def get_party_member(self, **kw):
        data = json.loads(request.httprequest.data)
        party = data['party']
        if party:
            party_id = request.env['event.event'].sudo().browse(int(party))
            if party_id:
                return {
                    'member': party_id.member_id.id,
                    'member_name': party_id.member_id.name,
                    'num': party_id.member_id.membership_no,
                    'halls': party_id.hall_id,
                    'halls_name': [hall_id.name for hall_id in party_id.hall_id],
                }

    @http.route(['/guest/form/submit'], type='http', auth="public", website=True)
    def guest_registration_form_submit(self, **post):
        guest_vals = []
        sports_ids = [int(sport_id) for sport_id in request.httprequest.form.getlist('sport_ids')]

        if post.get('guest_no') and int(post.get('guest_no')) > 0:
            if int(post.get('guest_no')) == 2:
                if post.get('guest_name_1') and post.get('guest_name_2'):
                    post['guest_no'] = '2'
                else:
                    post['guest_no'] = '1'


            for i in range(0, int(post.get('guest_no'))):
                j = int(i) + 1
                val = (0, 0, {
                    'guest_name': post.get('guest_name_' + str(j)),
                })
                guest_vals.append(val)
            selected_option = post.get('entry')
            values = {'guest_name': post.get('guest_name'),
                      # 'registration_date': formatted_datetime1 if request.env.user.tz == "UTC" else dt11,
                      'entry_reason': post.get('entry'),
                      'membership_no': post.get('membership_no') if post.get('membership_no') else False,
                      'member_id': int(post.get('partner_id')) if post.get('partner_id') else False,
                      'guest_id_proof': post.get('guest_id_proof'),
                      'guest_line_ids': guest_vals}

            guest = request.env['guest.registration'].sudo().create(values)
            if post.get('entry'):
                if selected_option == 'sports':
                    guest.write({'sports_ids': sports_ids})
                elif selected_option == 'party':
                    guest.write({'entry_party_id': int(post.get('entry_party_id')),
                                 })
                elif selected_option == 'event':
                    guest.write({'entry_reason_id': int(post.get('entry_reason_id')),
                                 })
                elif selected_option == 'visitor':
                    guest.write({'meeting_person': post.get('meeting_person'),
                                 'visitor_company': post.get('visitor_company'),
                                 })
                elif selected_option == 'mnc':
                    guest.write({'meeting_name': post.get('meeting_name'),
                                 })
                else:
                    guest.write({'entry_reason_id': False})

            member_renewal = request.env['res.partner'].sudo().search([])
            today = date.today()
            reasons = request.env['event.event'].sudo().search(
                [('date_end', '>=', today), ('guest_event_type', '=', 'event')])
            party_reasons = request.env['event.event'].sudo().search(
                [('date_end', '>=', today), ('guest_event_type', '=', 'party')])
            sports = request.env['sports.activity'].sudo().search([])

            values_d = {}
            values_d.update({'members': member_renewal,
                             'reasons': reasons,
                             'p_reasons': party_reasons,
                             'sports': sports, })
            return request.render("kg_membership.website_guest_registration",
                                  values_d)
        else:
            member_renewal = request.env['res.partner'].sudo().search([])
            today = date.today()
            reasons = request.env['event.event'].sudo().search(
                [('date_end', '>=', today), ('guest_event_type', '=', 'event')])
            party_reasons = request.env['event.event'].sudo().search(
                [('date_end', '>=', today), ('guest_event_type', '=', 'party')])
            sports = request.env['sports.activity'].sudo().search([])
            values = {}
            values.update({'members': member_renewal,
                           'reasons': reasons,
                           'p_reasons': party_reasons,
                           'sports': sports, })
            return request.render("kg_membership.website_guest_registration", values)
