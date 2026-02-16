

import base64
import os

from werkzeug.utils import secure_filename

from odoo import fields
from odoo import tools, _

from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo import http
from odoo.http import request, route, _logger
from odoo.addons.portal.controllers import portal
from odoo.addons.portal.controllers.portal import pager as portal_pager
from odoo.exceptions import ValidationError

class MemberCustomerPortal(portal.CustomerPortal):
    MANDATORY_BILLING_FIELDS = ['name', 'email', 'street', 'city', 'country_id']
    OPTIONAL_BILLING_FIELDS = [*portal.CustomerPortal.OPTIONAL_BILLING_FIELDS, "phone", "passport_no", "residence_id",'whatsapp_no','image_1920']

    def on_account_update(self, values, partner):
        values_to_check = ['passport_no', 'residence_id', 'phone', 'street', 'city', 'zipcode',
                           'whatsapp_no','image_1920']
        updated_values = {}
        # if values.get('image_1920'):
        #     partner.image_1920 = values.get('image_1920')

        if 'passport_no' in values and values['passport_no'] != partner.passport_no:
            # Create a history record
            self.create_passport_history(partner, partner.passport_no)

        for field_name in values_to_check:
            if field_name in values:
                if values[field_name] != getattr(partner, field_name):
                    updated_values[field_name] = values[field_name]

        if updated_values:
            self.send_update_notification(partner, updated_values)

        # Update partner details
        super(MemberCustomerPortal, self).on_account_update(values, partner)

    def send_update_notification(self, partner, updated_values):
        receiver = request.env.ref('kg_membership.group_manager')
        template_download_id = request.env.ref("kg_membership.mail_template_manager")
        user = request.env.user

        if receiver.sudo().users:
            msg = '<p>Dear Managers,</p><br/>'
            msg += f"The following fields have been updated by {user.name} with membership number {user.partner_id.membership_no}:<br/><br/>"

            for field_name, new_value in updated_values.items():
                field_label = field_name.replace('_', ' ').title()
                msg += f"- {field_label}: {new_value}<br/>"

            msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email.</p>'
            to_mail = "membership@indiaclubdubai.com"

            email_values = {'email_from':'notifications@indiaclubdubai.com','email_to': to_mail,
                            'body_html': msg}
            request.env['mail.template'].sudo().browse(template_download_id.id).send_mail(partner.id, email_values=email_values, force_send=True)
        else:
            _logger.warning("Unable to send update notification. Manager email not found.")

    def create_passport_history(self, partner, old_passport_no):
        history = request.env['passport.history'].sudo().search([
            ('partner_id', '=', partner.id),
            ('passport_no', '=', old_passport_no)
        ])

        if not history:
            history_vals = {
                'partner_id': partner.id,
                'passport_no': old_passport_no,
                'date_updated': fields.date.today(),
            }
            request.env['passport.history'].sudo().create(history_vals)

    def details_form_validate(self, data, partner_creation=False):
        error = dict()
        error_message = []
        # Validation
        for field_name in self.MANDATORY_BILLING_FIELDS:
            if not data.get(field_name):
                error[field_name] = 'missing'

        # email validation
        if data.get('email') and not tools.single_email_re.match(data.get('email')):
            error["email"] = 'error'
            error_message.append(_('Invalid Email! Please enter a valid email address.'))

        # vat validation
        partner = request.env.user.partner_id
        if data.get("vat") and partner and partner.vat != data.get("vat"):
            # Check the VAT if it is the public user too.
            if partner_creation or partner.can_edit_vat():
                if hasattr(partner, "check_vat"):
                    if data.get("country_id"):
                        data["vat"] = request.env["res.partner"].fix_eu_vat_number(int(data.get("country_id")), data.get("vat"))
                    partner_dummy = partner.new({
                        'vat': data['vat'],
                        'country_id': (int(data['country_id'])
                                       if data.get('country_id') else False),
                    })
                    try:
                        partner_dummy.check_vat()
                    except ValidationError as e:
                        error["vat"] = 'error'
                        error_message.append(e.args[0])
            else:
                error_message.append(_('Changing VAT number is not allowed once document(s) have been issued for your account. Please contact us directly for this operation.'))

        # error message for empty required fields
        if [err for err in error.values() if err == 'missing']:
            error_message.append(_('Some required fields are empty.'))

        unknown = [k for k in data if k not in self.MANDATORY_BILLING_FIELDS + self.OPTIONAL_BILLING_FIELDS]
        if unknown:
            error['common'] = 'Unknown field'
            error_message.append("Unknown field '%s'" % ','.join(unknown))

        return error, error_message


    @route(['/my/account'], type='http', auth='user', website=True)
    def account(self, redirect=None, **post):
        values = self._prepare_portal_layout_values()
        partner = request.env.user.partner_id
        values.update({
            'error': {},
            'error_message': [],
        })

        if post and request.httprequest.method == 'POST':
            error, error_message = self.details_form_validate(post)
            values.update({'error': error, 'error_message': error_message})
            values.update(post)
            if not error:
                values = {key: post[key] for key in self.MANDATORY_BILLING_FIELDS}
                values.update({key: post[key] for key in self.OPTIONAL_BILLING_FIELDS if key in post})
                for field in set(['country_id', 'state_id']) & set(values.keys()):
                    try:
                        values[field] = int(values[field])
                    except:
                        values[field] = False
                if post.get('image_1920'):
                    uploaded_image =  base64.b64encode(post.get('image_1920').read())
                    values.update({
                                   'image_1920': uploaded_image,
                                   })
                else:
                    uploaded_image = partner.image_1920


                    values.update({
                        'image_1920': uploaded_image,
                    })

                values.update({'zip': values.pop('zipcode', ''),
                               'passport_no': post.get('passport_no'),
                               # 'image_1920': uploaded_image,
                               'residence_id': post.get('residence_id')})

                if 'passport_no' in post and post['passport_no'] != partner.passport_no:
                    self.create_passport_history(partner, partner.passport_no)
                self.on_account_update(values, partner)
                partner.sudo().write(values)
                if redirect:
                    return request.redirect(redirect)
                return request.redirect('/my/home')

        countries = request.env['res.country'].sudo().search([])
        states = request.env['res.country.state'].sudo().search([])

        values.update({
            'partner': partner,
            'countries': countries,
            'states': states,
            'has_check_vat': hasattr(request.env['res.partner'], 'check_vat'),
            'partner_can_edit_vat': partner.can_edit_vat(),
            'redirect': redirect,
            'page_name': 'my_details',
        })

        response = request.render("portal.portal_my_details", values)
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Content-Security-Policy'] = "frame-ancestors 'self'"
        return response

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        Member = request.env['res.partner']
        if 'mem_count' in counters:
            partner = request.env.user.partner_id
            values['mem_count'] = Member.search_count([('id', '=', partner.id)])
        return values

    def _render_portal_mem_details(self, template, page, date_begin, date_end, sortby, filterby, domain,
                                   searchbar_filters,
                                   default_filter, url, history, page_name, key):
        values = self._prepare_portal_layout_values()
        Member = request.env['res.partner']
        partner = request.env.user.partner_id

        # count for pager
        # count = CourtBooking.sudo().search_count([])
        count = Member.search_count([('id', '=', partner.id)])

        # make pager
        pager = portal_pager(
            url=url,
            url_args={},
            total=count,
            page=page,
            step=self._items_per_page
        )

        # search the purchase orders to display, according to the pager data
        # domain = []
        domain = [('id', '=', partner.id)]
        orders = Member.sudo().search(
            domain,
            limit=self._items_per_page,
            offset=pager['offset']
        )
        request.session[history] = orders.ids[:100]

        values.update({
            'date': date_begin,
            key: orders,
            'page_name': page_name,
            'pager': pager,
            'sortby': sortby,
            'default_url': url,
        })
        return request.render(template, values)

    @http.route(['/membership/details', '/membership/details/page/<int:page>'], type='http', auth="user", website=True)
    def portal_mem_details_templ(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        return self._render_portal_mem_details(
            "kg_membership.portal_mem_details_template",
            page, date_begin, date_end, sortby, filterby,
            [],
            {},
            'all',
            "/membership/details",
            '',
            'mem_details',
            'mem_details'
        )

    @http.route(['/dependent/view/form'], type='http', auth="user", website=True)
    def portal_dependent_view_templt(self, **kw):
        country = request.env['res.country'].sudo().search([])
        states = request.env['res.country.state'].sudo().search([])
        profession = request.env['member.profession'].sudo().search([])
        occupation = request.env['member.occupation'].sudo().search([])
        designations = request.env['hr.job'].sudo().search([])
        employers = request.env['member.employer'].sudo().search([])
        industries = request.env['member.industry'].sudo().search([])

        return request.render('kg_membership.portal_dependent_template', {'partner_id': request.env.user.partner_id.id,
                                                                          'countries': country,
                                                                          'states': states,
                                                                          'professions': profession,
                                                                          'occupations': occupation,
                                                                          'designations': designations,
                                                                          'employers': employers,
                                                                          'industries': industries,

                                                                          })

    @http.route('/dependent/form/submit', type='http', auth="public", methods=['POST', 'GET'], website=True)
    def portal_dependent_submit(self, **post):
        if post and request.httprequest.method == 'POST':
            Dependent = request.env['res.partner'].sudo()
            parent_obj = request.env['res.partner'].browse(int(post.get('partner_id')))
            suffix = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S',
                      'T', 'U', 'V', 'W', 'X', 'Y', 'Z']
            count = 0
            for d in parent_obj.child_ids:
                count += 1
            vals = {
                'name': post.get('member_name'),
                'image_1920': base64.b64encode(post.get('photo').read()),
                'member_name': post.get('member_name'),
                'dob': post.get('dob'),
                'gender': post.get('gender'),
                'occupation_id': post.get('occupation_id'),
                'profession_id': post.get('professions'),
                'employer_id': post.get('employer_id'),
                'designation_id': post.get('designation_id'),
                'kg_industry_id': post.get('industry'),
                'marital_status': post.get('marital_status'),
                'passport_validity': post.get('passport_validity'),
                'residence_id': post.get('emirates_id'),
                'passport_no': post.get('passport_no'),
                'visa_validity': post.get('visa_validity'),
                'surname': post.get('surname'),
                'dependent_type': post.get('dependent_type'),
                'parent_id': post.get('partner_id'),
                'street': parent_obj.street,
                'street2': parent_obj.street2,
                'city': parent_obj.city,
                'state_id': parent_obj.state_id.id,
                'zip': parent_obj.zip,
                'country_id': parent_obj.country_id.id,
                # 'membership_no': parent_obj.membership_no + '-' + suffix[count],
                'free_member': True,
            }

            Dependent.create(vals)
            return request.render('kg_membership.dependent_thankyou_template', {})
        else:
            return request.render('kg_membership.dependent_member_adding_template',
                                  {'partner_id': request.env.user.partner_id.id})

    @http.route('/my/upload_dependent_photo', type='http', auth='user', website=True, csrf=False)
    def upload_dependent_photo(self, **post):
        try:
            child_id = post.get('child_id')
            file = post.get('image_file')

            if not child_id or not file:
                raise ValueError("Child ID or file is missing.")

            child = request.env['res.partner'].sudo().browse(int(child_id))
            if not child.exists():
                raise ValueError("Child not found.")

            uploaded_image = base64.b64encode(post.get('image_file').read())
            child.write({
                'image_1920': uploaded_image
            })

            return request.redirect('/membership/details')

        except Exception as e:
            _logger.error("Error uploading dependent photo: %s", e)

            return request.render('website.404', {'error_message': str(e)})

