# -*- coding: utf-8 -*-
from odoo import api, fields, models


class KGMarketingContact(models.Model):
    _inherit = 'res.partner'

    last_sale_order_date = fields.Datetime(string="Last Sale order Date", help="Recent Sale order Date of this contact",
                                           compute="_compute_last_saleorder")

    @api.depends('sale_order_ids')
    def _compute_last_saleorder(self):
        for record in self:
            sale_order_id = record.env['sale.order'].search([('partner_id', '=', record.id)], limit=1)
            record.last_sale_order_date = sale_order_id.create_date if sale_order_id else False

    custom_create_dates = fields.Integer(string='Created on Days', compute='_compute_custom_create_date')
    custom_last_time_entries_checked = fields.Integer(string='Latest Invoices & Payments Matching Days',
                                                      compute='_compute_custom_last_time_entries_checked')
    custom_last_sale_order_date = fields.Integer(string='Last Sale order Days',
                                                 compute="_compute_custom_last_sale_order_date", )

    custom_create_dates_int = fields.Integer(string='Created on Days')
    custom_last_time_entries_checked_int = fields.Integer(string='Latest Invoices & Payments Matching Days')
    custom_last_sale_order_date_int = fields.Integer(string='Last Sale order Days')

    @api.depends('create_date', 'custom_create_dates_int')
    def _compute_custom_create_date(self):
        for partner in self:
            if partner.create_date:
                today = fields.Date.today()
                create_date = fields.Date.to_date(partner.create_date)
                partner.custom_create_dates = (today - create_date).days
                partner.custom_create_dates_int = (today - create_date).days
            else:
                partner.custom_create_dates = 0
                partner.custom_create_dates_int = 0

    @api.depends('last_time_entries_checked', 'custom_last_time_entries_checked_int')
    def _compute_custom_last_time_entries_checked(self):
        for partner in self:
            if partner.last_time_entries_checked:
                today = fields.Date.today()
                last_time_entries_checked_date = fields.Date.to_date(partner.last_time_entries_checked)
                partner.custom_last_time_entries_checked = (today - last_time_entries_checked_date).days
                partner.custom_last_time_entries_checked_int = (today - last_time_entries_checked_date).days
            else:
                partner.custom_last_time_entries_checked = 0
                partner.custom_last_time_entries_checked_int = 0

    @api.depends('last_sale_order_date', 'custom_last_sale_order_date_int')
    def _compute_custom_last_sale_order_date(self):
        for record in self:
            if record.last_sale_order_date:
                today = fields.Date.today()
                last_sale_order_date = fields.Date.to_date(record.last_sale_order_date)
                record.custom_last_sale_order_date = (today - last_sale_order_date).days
                record.custom_last_sale_order_date_int = (today - last_sale_order_date).days
            else:
                record.custom_last_sale_order_date = 0
                record.custom_last_sale_order_date_int = 0
