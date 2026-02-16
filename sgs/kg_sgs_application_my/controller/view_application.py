from odoo import http
from odoo.http import request


class ViewApplication(http.Controller):
    @http.route('/my/user_applications/<int:senior_engineer_id>', type='http', auth='user', website=True)
    def user_applications(self, senior_engineer_id, page=1, **kw):
        try:
            page = int(page)
        except ValueError:
            page = 1


        per_page = 20

        offset = (page - 1) * per_page

        applications = request.env['sgs.application'].sudo().search([
            ('senior_engineer_id', '=', senior_engineer_id)
        ], limit=per_page, offset=offset)

        total_applications = request.env['sgs.application'].sudo().search_count([
            ('senior_engineer_id', '=', senior_engineer_id)
        ])

        total_pages = (total_applications + per_page - 1) // per_page

        return request.render('kg_sgs_application.template_user_applications', {
            'user': senior_engineer_id,
            'applications': applications,
            'page': page,
            'total_pages': total_pages,
        })
