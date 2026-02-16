# -*- coding: utf-8 -*-
# from odoo import http


# class DeductionManagement(http.Controller):
#     @http.route('/deduction_management/deduction_management/', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/deduction_management/deduction_management/objects/', auth='public')
#     def list(self, **kw):
#         return http.request.render('deduction_management.listing', {
#             'root': '/deduction_management/deduction_management',
#             'objects': http.request.env['deduction_management.deduction_management'].search([]),
#         })

#     @http.route('/deduction_management/deduction_management/objects/<model("deduction_management.deduction_management"):obj>/', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('deduction_management.object', {
#             'object': obj
#         })
