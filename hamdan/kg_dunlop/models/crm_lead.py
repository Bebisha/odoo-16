# -*- coding: utf-8 -*-

from odoo import fields, models, api


class CRMLead(models.Model):
    _inherit = 'crm.lead'

    vehicle_data = fields.Char(string="Vehicle", help="Enter Crm Vehicle Data of the Customer")
    crm_sequence = fields.Char(string="Sequence")
    is_dunlop_crm = fields.Boolean(related="company_id.dunlop")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = self.env.company
            if company.dunlop:
                vals['crm_sequence'] = self.env['ir.sequence'].next_by_code('lead.sequence') or 'New'
        return super(CRMLead, self).create(vals_list)

    def write(self, vals):
        """generating sequence when lead become opportunity"""
        res = super(CRMLead, self).write(vals)
        if vals.get('stage_id') and self.stage_id.is_won:
            vals['crm_sequence'] = self.env['ir.sequence'].next_by_code('crm.opportunity.sequence') or 'New'
            super(CRMLead, self).write({'crm_sequence': vals['crm_sequence']})
        return res
