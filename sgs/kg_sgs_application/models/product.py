# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SgsProduct(models.Model):
    _name = 'sgs.product'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Product"


    name = fields.Char(string='Name', )
    unique_id = fields.Char(string='Unique_id')
    brand_name = fields.Char('Brand', required=True)
    model_no = fields.Char('Model NO.', )
    dimension_size = fields.Char('Dimension/Size')
    # standard = fields.Char(string='standard')
    barcode = fields.Char('Barcode')
    test_report_date = fields.Date('Test Report Date')
    test_report = fields.Char('Test Report')
    factory = fields.Char('Factory')
    application_std = fields.Char('Test Report')
    sub_category_id = fields.Many2one('sgs.sub.category')
    country_id = fields.Many2one('res.country','Country Of Origin')
    country_name = fields.Char('country_name')
    application_id = fields.Many2one('sgs.application','Application')
    standard_id = fields.Many2one('sgs.standard', 'Standard')
    standard_ids = fields.Many2many('sgs.standard', string='Standard')
    standard_name = fields.Char(string='Standard Name', compute='_compute_standard_name', store=True)

    @api.depends('standard_ids')
    def _compute_standard_name(self):
        for record in self:
            record.standard_name = ', '.join(record.standard_ids.mapped('name'))

    sl_no = fields.Integer(string='Sl No.',compute='_compute_sl_no_sequence')
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    @api.model
    def create(self, vals):
        # standard_ids =vals['standard_ids']
        if vals.get('standard_name'):
            standard_name = vals['standard_name']
            name_list = [name.strip() for name in standard_name.split(',')]
            standards = self.env['sgs.standard'].sudo().search([('name', 'in', name_list)]).ids
            vals['standard_ids'] = [(6,0,standards)]
        return super(SgsProduct, self).create(vals)

    @api.depends('sl_no')
    def _compute_sl_no_sequence(self):
        number = 1
        for record in self.application_id.product_ids:
            record.sl_no = number
            number += 1
