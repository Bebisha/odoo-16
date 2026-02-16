# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class kg_timeoff_label_change(models.Model):
#     _name = 'kg_timeoff_label_change.kg_timeoff_label_change'
#     _description = 'kg_timeoff_label_change.kg_timeoff_label_change'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100
