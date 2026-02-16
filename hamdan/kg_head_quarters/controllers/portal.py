# -*- coding: utf-8 -*-

import base64
from collections import OrderedDict
from odoo.exceptions import AccessError, MissingError
from odoo import http
from odoo.http import request
from odoo.tools import image_process
from odoo.tools.translate import _
from odoo.addons.portal.controllers.portal import CustomerPortal


class JobApplicationsPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'job_applications_count' in counters:
            count = request.env['hr.applicant'].search_count([])
            if not request.env.user.user_has_groups('base.group_system'):
                count =request.env['hr.applicant'].search_count([('portal_user_id', '=', request.env.uid)])
            values['job_applications_count'] = count
        return values

    @http.route(['/my/job_applications', '/my/job_applications/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_sale_return(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        values = self._prepare_portal_layout_values()
        hr_applicant = request.env['hr.applicant']
        domain = []

        searchbar_sortings = {
            'date': {'label': _('Newest'), 'order': 'create_date desc'},
            'name': {'label': _('Name'), 'order': 'name'},
        }

        # default sort by value
        if not sortby:
            sortby = 'date'
        order = searchbar_sortings[sortby]['order']
        if not request.env.user.user_has_groups('base.group_system'):
            domain += [('portal_user_id','=',request.env.uid)]

        if date_begin and date_end:
            domain += [('create_date', '>', date_begin), ('create_date', '<=', date_end)]

        searchbar_filters = {
            'all': {'label': _('All'), 'domain': []},

        }
        # default filter by value
        if not filterby:
            filterby = 'all'
        domain += searchbar_filters[filterby]['domain']
        return_count = hr_applicant.search_count(domain)
        # pager
        pager = request.website.pager(
            url="/my/return_orders",
            url_args={'date_begin': date_begin, 'date_end': date_end, 'sortby': sortby},
            total=return_count,
            page=page,
            step=self._items_per_page
        )
        # content according to pager and archive selected
        orders = hr_applicant.search(domain, order=order, limit=self._items_per_page, offset=pager['offset'])
        request.session['my_job_application_history'] = orders.ids[:100]
        values.update({
            'date': date_begin,
            'applications': orders.sudo(),
            'page_name': 'Job_Applications',
            'default_url': '/my/return_orders',
            'pager': pager,
            'searchbar_filters': OrderedDict(sorted(searchbar_filters.items())),
            'searchbar_sortings': searchbar_sortings,
            'sortby': sortby,
        })
        return request.render("kg_head_quarters.portal_my_job_applications", values)