# -*- coding: utf-8 -*-
from odoo import models, fields, api


class CompareRemarksWizard(models.TransientModel):
    _name = 'compare.reason.wizard'
    _description = 'Product compare reason wizard'

    remarks = fields.Char("Remarks")

    def action_confirm(self):
        line_id = self.env['purchase.order.line'].browse(self._context.get('active_id'))
        if self.remarks:
            line_id.remarks = self.remarks