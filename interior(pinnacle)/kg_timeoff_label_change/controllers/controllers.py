# -*- coding: utf-8 -*-
# from odoo import http


# class KgTimeoffLabelChange(http.Controller):
#     @http.route('/kg_timeoff_label_change/kg_timeoff_label_change', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/kg_timeoff_label_change/kg_timeoff_label_change/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('kg_timeoff_label_change.listing', {
#             'root': '/kg_timeoff_label_change/kg_timeoff_label_change',
#             'objects': http.request.env['kg_timeoff_label_change.kg_timeoff_label_change'].search([]),
#         })

#     @http.route('/kg_timeoff_label_change/kg_timeoff_label_change/objects/<model("kg_timeoff_label_change.kg_timeoff_label_change"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('kg_timeoff_label_change.object', {
#             'object': obj
#         })
