# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    is_ticket_purchase = fields.Boolean(default=False)
    is_travel_tourism = fields.Boolean('IsTravelTourism', compute='compute_is_travel_tourism', help="IsTravelTourism")

    @api.depends('company_id')
    def compute_is_travel_tourism(self):
        """Function to determine whether company is travel & tourism"""
        for rec in self:
            rec.is_travel_tourism = False
            if rec.company_id.travel_tourism:
                rec.is_travel_tourism = True
