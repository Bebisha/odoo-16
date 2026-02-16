# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError


class UpdatePaymentTerm(models.Model):
    _name = 'update.payment.term'
    _description = 'Update Payment Term'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char("Name", default='New')
    company_id = fields.Many2one('res.company', string="Company")
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True)
    date = fields.Date(string="Requesting Date", default=fields.Date.today())
    previous_payment_term_id = fields.Many2one('account.payment.term', string="Payment Term")
    new_payment_term_id = fields.Many2one('account.payment.term', string="New Payment Term", required=True)
    sale_id = fields.Many2one('sale.order', string="Order")
    state = fields.Selection(
        selection=[('draft', 'Draft'), ('done', 'Done'), ('rejected', 'Rejected')], string='Status', required=True,
        readonly=True, tracking=True, default='draft')
    note = fields.Html(string="Notes")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'update.term') or _('New')
        return super(UpdatePaymentTerm, self).create(vals_list)

    @api.onchange('partner_id')
    def onchange_partner(self):
        default = self.partner_id.property_payment_term_id
        self.previous_payment_term_id = default.id

    def action_confirm(self):
        """ confirm function for update payment Term"""
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("Please get the Payment Term Approved before Confirmation"))
            rec.sale_id.payment_term_id = rec.new_payment_term_id.id
            rec.state = 'done'

    def action_sale_order(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Sale',
            'res_model': 'sale.order',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'current',
            'res_id': self.sale_id.id
        }

    def request(self):
        for rec in self:
            rec.is_req_for_approval = False
            rec.approval_state = 'request'
