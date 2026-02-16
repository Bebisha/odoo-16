from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager,_
import base64


class VendorController(http.Controller):
    @http.route(['/vendor_registration'], type='http', auth="user", website=True)
    def vendor_records(self):
        vendor_id = request.env['res.partner'].sudo().search([])
        values = {}
        values.update({'vendor_id': vendor_id})
        return request.render("vendor_registration_portal.vendor_portal", values)

    @http.route(["/thank/you"], type='http', auth='user', website=True)
    def vendor_thanks(self, **kw):
        file = kw.get('image')
        img_attachment = file.read()
        print('file---', file)
        print('type file---', type(file))
        print('img_attachment ----', img_attachment)
        countries = request.env['res.country'].sudo().search([])
        states = request.env['res.country.state'].sudo().search([])
        vendor_data = request.env['res.partner'].sudo().create({
            'image_1920': base64.b64encode(img_attachment),
            'name': kw.get('name'),
            'email': kw.get('email'),
            'phone': kw.get('phone'),
            'street': kw.get('street1'),
            'country_id': countries,
            'state_id': kw.get('state'),
            'website': kw.get('website'),
            'city': kw.get('city'),
            'zip': kw.get('zip'),
            # 'company_name': kw.get('company_name'),
            'company_type': kw.get('company_type'),
        })
        values = {
            'partners': vendor_data,
        }
        return request.render("vendor_registration_portal.vendor_show", values)


class PortalEvent(CustomerPortal):
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        values['vendor_count'] = request.env['res.partner'].search_count([])
        return values

    @http.route(["/my/vendor", "/my/vendor/page/<int:page>"], type='http', auth='user', website=True)
    def vendor_lists_views(self, page=1, sortby='name', search="",  search_in="all", **kw):
        sort_list = {
            # 'date': {'label': _('Newest'), 'order': 'create_date desc, id desc'},
            'name': {'label': _('Name'), 'order': 'name asc, id asc'},
        }
        default_oder_by = sort_list[sortby]['order']
        search_list = {
            'all': {'lable': 'All ', 'input': 'all', 'domain': []},
            'name': {'lable': 'Name ', 'input': 'name', 'domain': [('name', 'ilike', search)]},

        }
        print("gggghhhhh",search_list)
        search_domain = search_list[search_in]['domain']


        vendor_list = request.env['res.partner']
        vendor_total = vendor_list.search_count(search_domain)
        pager_details = pager(url="/my/vendor", total=vendor_total, page=page,
                              url_args={'sortby': sortby, 'search_in': search_in, 'search': search}, step=10)
        vendor = vendor_list.search(search_domain, limit=10, order=default_oder_by, offset=pager_details['offset'] )
        vals = {
            'vendors': vendor,
            'page_name': 'vendor_list_views', 'pager': pager_details, 'sortby': sortby, 'searchbar_sortings': sort_list, 'search_in': search_in,
            'searchbar_inputs': search_list, 'search': search,}

        return request.render("vendor_registration_portal.my_vendor_list_views", vals)

    @http.route(['/my/vendor/form<model("res.partner"):vendor_id>'], type='http', website=True)
    def VendorFormViews(self, vendor_id, **kw):
        values = {
            'vendor_form': vendor_id,
            'page_name': 'vendor_form_views',
        }
        return request.render("vendor_registration_portal.vendor_portal_form", values)

# from odoo import fields, http, _
# from odoo.http import request
# import base64
# from werkzeug.datastructures import FileStorage
#
#
# class VendorController(http.Controller):
#
#     @http.route(["/vendor-registration"], type='http', auth='public', website=True)
#     def vendor_records(self, **kw):
#         # request.env['res.partner'].sudo().search([])
#         # values = {
#         # 	'partners': partner_data,
#         # }
#         return request.render("vendor_registration_portal.vendor_portal", {})
#
#     @http.route(["/thank-you"], type='http', auth='user', website=True)
#     def vendor_thanks(self, **kw):
#         print('ngfgvcf',kw.get('logo_selection'))
#         file = kw.get("logo_selection")
#         print("ffffffffffff",file)
#         print("ffffffffffff",type(file))
#         attachment = file.read()
#         print(("tttttttttttt",attachment))
#
#         partner_data = request.env['res.partner'].sudo().create({
#             'name': kw.get('name'),
#             'email': kw.get('email'),
#             'phone': kw.get('phone'),
#             'company_name': kw.get('company_name'),
#             'image_1920': base64.b64encode(attachment),
#         })
#         values = {
#             'partners': partner_data,
#         }
#         return request.render("vendor_registration_portal.vendor_thanks", values)
#
#
# from odoo.addons.portal.controllers.portal import CustomerPortal
#
#
# class PortalEvent(CustomerPortal):
#     def _prepare_home_portal_values(self, counters):
#         values = super()._prepare_home_portal_values(counters)
#         values['vendor_count'] = request.env['res.partner'].search_count([])
#         return values
#
#     @http.route(["/my/vendor"], type='http', auth='public', website=True)
#     def vendor_lists_views(self, **kw):
#         vendor_list = request.env['res.partner']
#         vendor = vendor_list.search([])
#         vals = {'vendors': vendor, 'page_name': 'vendor_list_views'}
#
#         return request.render("vendor_registration_portal.my_vendor_list_views", vals)
#
#     @http.route(['/my/vendor/form<model("res.partner"):vendor_id>'], type='http', website=True)
#     def VendorFormViews(self, vendor_id, **kw):
#         values = {
#             'vendor_form': vendor_id,
#             'page_name': 'vendor_form_views',
#         }
#         return request.render("vendor_registration_portal.vendor_portal_form", values)
#
#     # if kw.get('file', False):
#     #     print("ffffff",kw.get('file'))
#     #     Attachments = request.env['ir.attachment']
#     #     name = request.env.user.name
#     #     file = kw.get('file')
#     #
#     #     attachment_id = Attachments.sudo().create({
#     #         'name': name,
#     #         'type': 'binary',
#     #         'res_model': 'res.partner',
#     #         'res_id': partner_data.id,
#     #         'datas': base64.encodebytes(file.read()),
#     #     })
#     #     print("dddddddd",attachment_id)
#     #     partner_data.write({
#     #         'image_1920': attachment_id.datas
#     #     }),
#
#     # @http.route('/project/uploaded', type='http', auth="public", website=True)
#     # def upload_files(self, **post):
#     #     values = {}
#     #     if post.get('attachment', False):
#     #         Attachments = request.env['ir.attachment']
#     #         name = post.get('attachment').filename
#     #         file = post.get('attachment')
#     #         project_id = post.get('project_id')
#     #         attachment = file.read()
#     #         attachment_id = Attachments.sudo().create({
#     #             'name': name,
#     #             'datas_fname': name,
#     #             'res_name': name,
#     #             'type': 'binary',
#     #             'res_model': 'model.model',
#     #             'res_id': project_id,
#     #             'datas': attachment.encode('base64'),
#     #         })
#     #         value = {
#     #             'attachment': attachment_id
#     #         }
#     #         return request.render("vendor_registration_portal.detail", value)
#
#     # @http.route('/registered', auth='public', methods=['GET', 'POST'], website=True)
#     # def registration_submit(self, *args, **kw):
#     #     image = kw.get('image_1920', False)
#     #
#     #     kw.update({
#     #         'free_member': True,
#     #         'image_1920': base64.encodestring(image.read()) if image else False
#     #     })
#     #     member = request.env['res.partner'].sudo().create(kw)
#
#     # import base64
#     # @http.route('/create/application', type="http", auth="public", website=True)
#     # def create_student(self, **kw):
#     #     file = kw.get('image')
#     #
#     # img_attachment = file.read()
#     # request.env['op.admission'].sudo().create({
#     #     'image': base64.b64encode(img_attachment),
#     # })
