from odoo import http
from odoo.http import request, Response
from odoo.addons.portal.controllers import portal
from odoo.addons.portal.controllers.portal import pager as portal_pager


class CustomerPortal1(portal.CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        CourtBooking = request.env['member.approval']
        if 'booking_count' in counters:
            partner = request.env.user.partner_id
            values['booking_count'] = CourtBooking.search_count([('member_id', '=', partner.id)])
            # values['booking_count'] = CourtBooking.search_count([('partner_id', '=', request.env.user.partner_id.id)])
        return values

    def _render_portal_booking(self, template, page, date_begin, date_end, sortby, filterby, domain, searchbar_filters,
                               default_filter, url, history, page_name, key):
        values = self._prepare_portal_layout_values()
        CourtBooking = request.env['member.approval']
        partner = request.env.user.partner_id

        domain = [('member_id', '=', partner.id)]

        count = CourtBooking.sudo().search_count(domain)

        pager = portal_pager(
            url=url,
            url_args={},
            total=count,
            page=page,
            step=self._items_per_page
        )

        orders = CourtBooking.sudo().search(
            domain,
            order='name desc',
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

    @http.route(['/booking/booking', '/booking/booking/page/<int:page>'], type='http', auth="user", website=True)
    def portal_booking_templ(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        return self._render_portal_booking(
            "kg_booking_portal.portal_booking_template",
            page, date_begin, date_end, sortby, filterby,
            [],
            {},
            'all',
            "/booking/booking",
            '',
            'booking',
            'booking'
        )

    @http.route(['/booking/court'], type='http', auth="user", website=True)
    def portal_booking_court_templt(self, **kw):
        access_token = kw.get('access_token')
        booking = request.env['member.approval'].sudo().search([('access_token', '=', access_token)])
        # values = self._prepare_portal_layout_values()

        values={'booking': booking,
                  'booking_no': booking.name,
                  'booking_date': booking.booking_date.date(),
                  'date_from': booking.date_from,
                  'sports_activity': booking.sports_activity.activity,
                  'court_id': booking.court_id.name,
                  'slot_id': booking.slot_id.slot,
                  'state': booking.state,
                  'member_name': booking.member_id.name,
                  'access_token': access_token,
                  'membership_no': booking.member_id.membership_no,
                  'member_email': booking.member_id.email,
                  'logged_partner': request.env.user.partner_id.id}
        # values = self._prepare_portal_layout_values()


        # vals = self._get_page_view_values(document=booking, access_token=access_token, values=values, session_history='booking_history', no_breadcrumbs=False, **kw)

        return request.render('kg_booking_portal.portal_court_booking_template', values)
