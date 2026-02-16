# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError, ValidationError


class UpdateCreditLimit(models.Model):
    _name = 'update.credit.limit'
    _description = 'Update Partner Credit Limit'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'partner_id'

    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True, required=True)
    date = fields.Date(string="Requesting Date", default=fields.Date.today())
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string='Status', tracking=True, default='draft')
    requested_user_id = fields.Many2one('res.users', readonly=True, default=lambda self: self.env.user)
    sale_order_id = fields.Many2one('sale.order', string="Sale order")
    total_due_amt = fields.Monetary(string="Total Due Amount", related='partner_id.credit', readonly=True)
    credit_limit_amt = fields.Float(string="Update Credit Limit", readonly=False)
    current_credit_limit = fields.Float(string="Current Credit Limit", readonly=True, related='partner_id.credit_limit')
    company_id = fields.Many2one('res.company', string="Company")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    note = fields.Html(string="Notes")

    def confirm_credit_limit_req(self):
        sale_id = self.env['update.credit.limit'].search(
            [('sale_order_id', '=', self.sale_order_id.id), ('state', '=', 'draft')])
        if len(sale_id) > 1:
            raise ValidationError(
                _("credit limit request is duplicated for same sale order %s ! Please check" % self.sale_order_id.name))
        else:
            self.state = 'approved'
            self.partner_id.credit_limit = self.credit_limit_amt
            mail_template = self.env.ref('partner_credit_limit.partner_credit_limit_req_info')
            if mail_template:
                mail_template.sudo().send_mail(self.id, force_send=True)

    def reject_credit_limit_req(self):
        self.state = 'rejected'
        mail_template = self.env.ref('partner_credit_limit.partner_credit_limit_req_info')
        if mail_template:
            mail_template.sudo().send_mail(self.id, force_send=True)
