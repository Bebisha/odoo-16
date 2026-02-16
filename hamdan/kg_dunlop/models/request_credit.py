# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError


class RequestCredit(models.Model):
    _name = 'request.credit'
    _description = 'Request Credit'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char("Name", default='New')
    user_id = fields.Many2one('res.users', string="Requested by", tracking=True)
    date = fields.Date(string="Date")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    amount = fields.Monetary(string="Amount", currency_field='currency_id', tracking=True)
    email = fields.Char(string="Email", tracking=True)
    phone = fields.Char(string="Phone", tracking=True)
    sale_id = fields.Many2one('sale.order', string="Order")
    company_id = fields.Many2one('res.company', string="Company")
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True,
                                 domain=[('is_credit_customer', '=', True)], )
    document_ids = fields.One2many('credit.documents', 'request_credit_id', string="Documents")
    state = fields.Selection(
        selection=[('draft', 'Draft'), ('done', 'Done'), ('rejected', 'Rejected')], string='Status', required=True,
        readonly=True, tracking=True, default='draft')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'request.credit') or _('New')
        return super(RequestCredit, self).create(vals_list)

    def action_confirm(self):
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("Please get the Credit Request Approved before Confirmation"))
            if rec.partner_id:
                rec.partner_id.use_partner_credit_limit = True
                rec.partner_id.credit_limit = rec.amount
                rec.state = 'done'
                message = _("The Credit limit was Successfully Increased!")
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'type': 'success',
                        'message': message,
                        'next': {'type': 'ir.actions.act_window_close'},
                    }
                }


class CreditDocuments(models.Model):
    _name = 'credit.documents'
    _description = 'Credit Document'

    name = fields.Char(string="Name")
    email = fields.Char(string="Email")
    mob_no = fields.Char(string="Phone")
    moci_attachment_id = fields.Binary("MOCI")
    cr_attachment_id = fields.Binary("CR")
    vat_attachment_id = fields.Binary("VAT")
    credit_app_attachment_id = fields.Binary("Credit Application")
    expiry_date = fields.Date(string="Exp Date")
    request_credit_id = fields.Many2one('request.credit', string="Credit Reference")
    partner_id = fields.Many2one('res.partner', string="Credit Reference")
