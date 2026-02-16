from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES

from odoo.exceptions import UserError

class AccountInvoiceInh(models.Model):
    _inherit = "account.move"

    buyer_ord_no = fields.Char()
    buyer_date = fields.Date()
    project_id = fields.Many2one('project.project')
    estimation_id = fields.Many2one('crm.estimation')

    def image_data_get_sign(self):
        if self.env.ref('kg_hrms.group_general_manager').users.ids:
            usr = self.sudo().env.ref('kg_hrms.group_general_manager').users.ids[0]
            name = self.sudo().env['res.users'].browse(usr)
            return name.sudo().sign_signature
        else:
            return ""

class AccountPayment(models.Model):
    _name = "account.payment"
    _inherit = ['account.payment', 'approval.mixin']

    job_no = fields.Char(string="Job No")
    job_no_id = fields.Many2one('project.project', string="Job No")
    job_name = fields.Char(string="Job Name")
    lpo_amount = fields.Monetary(string="LPO Amount")
    lpo_no_id = fields.Many2one('purchase.order', string="LPO NO")
    lpo_no = fields.Char(string="LPO Number")
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_approver = fields.Boolean(compute='compute_is_approver')

    @api.onchange('job_no_id')
    def onchange_job_no_id(self):
        if self.job_no_id:
            self.job_name = self.job_no_id.name

    @api.onchange('lpo_no_id')
    def onchange_lpo_no_id(self):
        if self.lpo_no_id:
            self.lpo_amount = self.lpo_no_id.amount_total

    # def action_post(self):
    #     res = super(AccountPayment, self).action_post()
    #     if self.payment_type == 'outbound':
    #         if self.approval_state != 'approve':
    #             raise UserError(_("You cannot do this action without approval"))
    #     return res

    def compute_is_approver(self):
        for rec in self:
            rec.is_approver = rec.show_approval_buttons()
