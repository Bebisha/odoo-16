# -*- coding: utf-8 -*-
from odoo import api, fields, models


class MarketingCampaignInh(models.Model):
    _inherit = 'marketing.campaign'

    @api.onchange('model_id')
    def _onchange_model_id(self):
        if self.model_id.model == 'res.partner':
            self.refresh_contact_field()
        elif self.model_id.model == 'crm.lead':
            self.refresh_lead_field()
        return super(MarketingCampaignInh, self)._onchange_model_id()

    def refresh_contact_field(self):
        partner_id = self.env['res.partner'].sudo().search([])
        for rec in partner_id:
            rec._compute_custom_create_date()
            rec._compute_custom_last_time_entries_checked()
            rec._compute_custom_last_sale_order_date()

    def refresh_lead_field(self):
        lead_id = self.env['crm.lead'].sudo().search([])
        for rec in lead_id:
            rec._compute_crm_custom_create_date()
