# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class SgsProduct(models.Model):
    _name = 'sgs.product'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Product"



    name = fields.Char(string='Name', required=True)
    brand_name = fields.Char('Brand', required=True)
    model_no = fields.Char('Model NO.', required=True)
    dimension_size = fields.Char('Dimension/Size')
    barcode = fields.Char('Barcode')
    test_report_date = fields.Date('Test Report Date')
    test_report = fields.Char('Test Report', required=True)
    factory = fields.Char('Factory', required=True)
    application_std = fields.Char('Test Report')
    sub_category_id = fields.Many2one('sgs.sub.category')
    country_id = fields.Many2one('res.country','Country Of Origin')
    standard_id = fields.Many2one('sgs.standard','Standard')
    application_id = fields.Many2one('sgs.application','Application')

    sl_no = fields.Integer(string='Sl No.',compute='_compute_sl_no_sequence')


    @api.depends('sl_no')
    def _compute_sl_no_sequence(self):
        number = 1
        for record in self.application_id.product_ids:
            record.sl_no = number
            number += 1



