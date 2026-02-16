from odoo import models, fields, api, _
from odoo.tools.translate import _
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    warning_stage = fields.Float(string='Warning Amount',
                                 help="A warning message will appear once the selected customer is crossed warning amount."
                                      "Set its value to 0.00 to disable this feature", company_dependent=True)
    blocking_stage = fields.Float(string='Blocking Amount',
                                  help="Cannot make sales once the selected customer is crossed blocking amount."
                                       "Set its value to 0.00 to disable this feature", company_dependent=True)
    due_amount = fields.Float(string="Total Amount", compute="compute_due_amount", company_dependent=True)
    active_limit = fields.Boolean("Active Credit Limit", default=False, company_dependent=True)

    def compute_due_amount(self):
        for rec in self:
            if not rec.id:
                continue
            debit_amount = rec.debit
            credit_amount = rec.credit
            rec.due_amount = credit_amount - debit_amount

    @api.constrains('warning_stage', 'blocking_stage')
    def constrains_warning_stage(self):
        if self.active_limit:
            if self.warning_stage >= self.blocking_stage:
                if self.blocking_stage > 0:
                    raise UserError(_("Warning amount should be less than Blocking amount"))


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    has_due = fields.Boolean()
    is_warning = fields.Boolean()
    due_amount = fields.Float(related='partner_id.due_amount')
    capital_purchase = fields.Boolean(string="Capital Purchase")

    def action_confirm(self):
        """To check the selected vendors due amount is exceed than blocking stage"""
        if self.partner_id.active_limit:
            if self.due_amount >= self.partner_id.blocking_stage:
                if self.partner_id.blocking_stage != 0:
                    raise UserError(_("This Vendor's  is in  Blocking Stage and has %s to pay") % self.due_amount)
        return super(PurchaseOrder, self).action_confirm()

    @api.onchange('partner_id')
    def check_due(self):
        """To show the due amount and warning stage"""
        if self.partner_id and self.partner_id.due_amount > 0:
            self.has_due = True
        else:
            self.has_due = False
        if self.partner_id and self.partner_id.active_limit:
            if self.due_amount >= self.partner_id.warning_stage:
                if self.partner_id.warning_stage != 0:
                    self.is_warning = True
        else:
            self.is_warning = False
