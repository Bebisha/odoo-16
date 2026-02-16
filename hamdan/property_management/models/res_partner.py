# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    kg_licence_number = fields.Char(string="Licence Number")
    kg_expiry_date = fields.Date(string="Expiry Date")
    is_agent = fields.Boolean(string="Is Agent", default=False)
    partner_company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    real_estate = fields.Boolean('Real estate', related="partner_company_id.real_estate", copy=False)
    property_contract_ids = fields.One2many('property.contract', 'customer_id', string="Property Contract",
                                            compute='compute_contract_ids', store=True)
    contract_count = fields.Integer(compute='compute_count',store=True)

    def compute_contract_ids(self):
        for rec in self:
            rec.property_contract_ids = False
            contract_ids = self.env['property.contract'].search([('customer_id', '=', rec.id)], order='id desc')
            if contract_ids:
                rec.property_contract_ids = contract_ids

    def get_property_contract(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Property Contract',
            'view_mode': 'tree,form',
            'res_model': 'property.contract',
            'domain': [('id', 'in', self.property_contract_ids.ids)],
            'context': "{'create': False}"
        }

    def compute_count(self):
        for record in self:
            record.contract_count = self.env['property.contract'].search_count(
                [('id', 'in', self.property_contract_ids.ids)])
