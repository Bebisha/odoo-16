# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import UserError


class TravelPurchaseRequisition(models.Model):
    _name = "purchase.requisition"
    _inherit = ['purchase.requisition', 'approval.mixin']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    def action_in_progress(self):
        res = super(TravelPurchaseRequisition, self).action_in_progress()
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("You cannot Confirm the Sale order without the Approval"))
        return res
