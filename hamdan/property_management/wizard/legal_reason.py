# -*- coding: utf-8 -*-

from odoo import fields, models


class LegalReason(models.TransientModel):
    _name = 'legal.case.reason'
    _description = 'Legal Case Reason'

    reason = fields.Char(string="Reason", required=True)

    def action_reason(self):
        contract_id = self.env['property.contract'].browse(self._context.get('active_id'))
        contract_id.write({
            'state': 'legal_case',
            'is_legal_case': True,
            'legal_case_reason': self.reason
        })
