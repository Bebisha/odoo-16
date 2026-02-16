from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request, Response
from odoo.addons.portal.controllers import portal
from odoo.addons.portal.controllers.portal import pager as portal_pager


class CustomerPortal1(portal.CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        AffiliationRequest = request.env['affiliation.request']

        if 'req_count' in counters:
            partner = request.env.user.partner_id
            values['req_count'] = AffiliationRequest.search_count([('partner_id', '=', partner.id)])
        return values

    def _render_portal_affiliation_requests(self, template, page, date_begin, date_end, sortby, filterby, domain, searchbar_filters,
                               default_filter, url, history, page_name, key,download=False,):
        values = self._prepare_portal_layout_values()
        AffiliationRequest = request.env['affiliation.request']
        partner = request.env.user.partner_id

        # count for pager
        # count = CourtBooking.sudo().search_count([])
        count = AffiliationRequest.search_count([('partner_id', '=', partner.id)])

        # make pager
        pager = portal_pager(
            url=url,
            url_args={},
            total=count,
            page=page,
            step=self._items_per_page
        )


        # domain = []
        domain = [('partner_id', '=', partner.id)]
        orders = AffiliationRequest.sudo().search(
            domain,
            limit=self._items_per_page,
            offset=pager['offset']
        )
        request.session[history] = orders.ids[:100]
        base_url = http.request.httprequest.host_url  # Get base URL

        values.update({
            'date': date_begin,
            key: orders,
            'page_name': page_name,
            'pager': pager,
            'sortby': sortby,
            'default_url': url,
            'base_url': base_url,
        })
        return request.render(template, values)

    @http.route(['/affiliation/requests', '/affiliation/requests/page/<int:page>'], type='http', auth="user", website=True)
    def portal_affiliation_templ(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        return self._render_portal_affiliation_requests(
            "kg_membership.portal_affiliation_template",
            page, date_begin, date_end, sortby, filterby,
            [],
            {},
            'all',
            "/affiliation/requests",
            '',
            'affiliation',
            'affiliation',
        )

    def _prepare_quotations_domain(self, partner):
        return [
            ('message_partner_ids', 'child_of', [partner.commercial_partner_id.id]),
            ('state', 'in', ['draft','sent', 'cancel'])
        ]

    def _prepare_orders_domain(self, partner):
        return [
            ('message_partner_ids', 'child_of', [partner.commercial_partner_id.id]),
            ('state', 'in', ['draft','sale', 'done'])
        ]



