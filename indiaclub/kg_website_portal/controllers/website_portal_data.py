from odoo import http
from odoo.http import request


class WebsiteForm(http.Controller):

    @http.route(['/Membership'], type='http', auth="user", website=True, sitemap=True)
    def membership(self, **post):
        user = request.env.user.partner_id.id
        if request.env.user.has_group('base.group_system'):
            partners = request.env['res.partner'].sudo().search([('free_member', '=', True)])
        else:
            partners = request.env['res.partner'].sudo().browse(user)

        category = request.env['member.category'].sudo().search([])
        member_renewal = request.env['membership.renewal'].sudo().search([])
        values = {}
        values.update({'partners': partners,
                       'categories': category,
                       'members': member_renewal})
        return request.render("kg_website_portal.online_membership_renewal_form", values)

    @http.route(['/add_dependant_lines'], type='json', auth="public", website=True, sitemap=True)
    def add_dependant_lines(self, **kwargs):
        """A Method used to add Academic details of the applicant.

        Returns:
            It returns True after creating the record for
            the education of the applicant.
        """

        partner_id = request.env['res.partners'].browse(kwargs.get('depend_partner')).id
        vals = {
            'member_name': partner_id.name,
            'member_no': partner_id.membership_no
        }

        return vals

    @http.route(['/Membership/submit'], type='json', auth='public', website=False, csrf=False, Methods=['POST'])
    def membership_renewal_submit_form(self, **kw):
        # partner = request.env['res.partner'].sudo().browse(int(post.get('partner_id')))
        # member = request.env['member.registration'].sudo().search([('member_id', '=', partner.id)])
        # club = post.get('club_member')
        membership_no = kw['membership_no']
        partner_id = int(kw['partner_id'])
        club_member = kw['club_member']
        category_id = int(kw['category_id'])
        membership_expiry_date = kw['membership_expiry_date']
        rejoin_date = kw['rejoin_date']
        no_of_month = kw['no_of_month']
        prev_club_member = kw['prev_club_member']
        prev_category_id = int(kw['prev_category_id'])
        prev_membership_no = kw['prev_membership_no']
        prev_membership_expiry_date = kw['prev_membership_expiry_date']
        prev_club_total_invoice_amount = kw['prev_club_total_invoice_amount']
        renewal_lines = []
        for i in kw['depend_members']:
            if i:
                renewal_lines.append((0, 0, {
                    'member_name': i['member_name'],
                    'surname': i['surname'],
                    'member_no': i['membership_no'],
                    'dob': i['dob'],
                    # 'age': i['age'],
                    'type': i['dependent_type']
                }))
        renewal_id = request.env['membership.renewal'].sudo().create({'partner_id': partner_id,
                                                                      'club_member': club_member,
                                                                      'membership_category': category_id,
                                                                      'membership_no': membership_no,
                                                                      'membership_expiry': membership_expiry_date,
                                                                      'rejoin_date': rejoin_date,
                                                                      'no_months': no_of_month,
                                                                      'club_member_previous': prev_club_member,
                                                                      'membership_category_previous': prev_category_id,
                                                                      'membership_no_previous': prev_membership_no,
                                                                      'membership_expiry_previous': prev_membership_expiry_date,
                                                                      'invoice_amount': prev_club_total_invoice_amount,
                                                                      'line_ids': renewal_lines})
        return renewal_id

    @http.route(['/thankyou/member/'], type='http', auth="public", website=True)
    def thanks_membership(self, **post):
        return request.render("kg_website_portal.renewal_submit_form", {})
