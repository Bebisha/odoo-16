from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, \
    pager as portal_pager
import base64


class WebsiteVendorRegistration(http.Controller):
    @http.route(['/vendor_registration'], type='http', auth="user", website=True)
    def vendor_registration(self):
        vendor_id = request.env['res.partner'].sudo().search([])
        values = {}
        values.update({'vendor_id': vendor_id})
        return request.render("vendor_registration_portal.vendor_registration_form", values)

    @http.route(["/thank_you"], type='http', auth='user', website=True)
    def vendor_submit(self, **kw):
        file = kw.get('image')
        img_attachment = file.read()
        print('file---',file)
        print('type file---',type(file))
        print('img_attachment ----',img_attachment)
        vendor_data = request.env['res.partner'].sudo().create({
            'image_1920': base64.b64encode(img_attachment),
            'company_type': 'company',
            'name': kw.get('name'),
            'email': kw.get('email'),
            'phone': kw.get('phone'),
            # # 'company_name': kw.get('company_name'),
            # # 'function': kw.get('company_name'),
            'street': kw.get('street'),
            'zip': kw.get('postal_code'),
            'city': kw.get('city'),
            'website': kw.get('website_link'),
        })
        values = {
            'partners': vendor_data,
        }
        return request.render("vendor_registration_portal.vendor_submit", values)


class PortalEvent(CustomerPortal):
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        values['count'] = request.env['res.partner'].search_count([])
        return values

    @http.route(["/my_vendor_list"], type='http', auth='public', website=True)
    def vendors_list_views(self, **kw):
        vendor_list = request.env['res.partner']
        vendor = vendor_list.search([])
        vals = {
            'vendors': vendor,
            'page_name': 'vendors_list_views'
        }
        return request.render("vendor_registration_portal.vendors_list_views", vals)

    @http.route(['/my_vendor_form<model("res.partner"):vendor_id>'], type='http', website=True)
    def vendors_form_views(self, vendor_id, **kw):
        values = {
            'vendor_form': vendor_id,
            'page_name': 'vendor_registration_portal_form',
        }
        return request.render("vendor_registration_portal.vendor_registration_portal_form", values)
