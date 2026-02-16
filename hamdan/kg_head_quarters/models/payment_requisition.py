# -*- coding: utf-8 -*-

from odoo import fields, models, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError


class PaymentRequisition(models.Model):
    _name = 'hr.payment.requisition'
    _description = 'Payment Requisition'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default="New", string='PRN', copy=False, help="Code")
    company_id = fields.Many2one('res.company', 'Company', readonly=True, help="Company",
                                 default=lambda self: self.env.user.company_id)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    date_request = fields.Date(string='Date', required=True, readonly=True,
                               help="Requested date",
                               states={'draft': [('readonly', False)]}, default=fields.Date.today())
    employee_id = fields.Many2one('hr.employee', string='Payee Name', required=True, help="Employee",
                                  default=lambda self: self.env.user.employee_id.id,
                                  )
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    journal_id = fields.Many2one('account.journal', string="Journal")
    payment_user_to = fields.Many2one('res.users', string='Payment To', help='Payment To which user dept',
                                      )
    payment_user_from = fields.Many2one('res.users', string='Payment From', help="Payment from which user dept",
                                        )
    # payment_user_from = fields.Many2one('res.users', string='Payment From', help="Payment from which user dept",
    #                                     required=True)
    department_to = fields.Many2one('hr.department', string='Department To', help='Payment To which dept',
                                    )
    department_from = fields.Many2one('hr.department', string='Department From', help='Payment from which dept',
                                      )
    account_id = fields.Many2one('account.account', string='Payment Account', required=True)
    employee_dept_id = fields.Many2one('hr.department', string='Division', related='employee_id.department_id')
    notes = fields.Html(string='Notes')
    payment_type = fields.Selection([
        ('cash', 'Cash'), ('cheque', 'Cheque'), ('bank_transfer', 'Bank Transfer')
    ], string="Payment Type", required=True)
    payment_req_ids = fields.One2many('payment.requisition.line', 'payment_req_id', string="Payment Requisition")
    state = fields.Selection([('draft', 'Draft'),
                              ('request', 'Request'),
                              ('approved', 'Approved'),
                              ('cancel', 'Cancel'),
                              ('rejected', 'Refused')], string='Status', default='draft',
                             )
    amount_total = fields.Monetary(string='Amount Total', help='Total Amount to be paid', compute='_compute_total')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.depends('payment_req_ids.sub_total')
    def _compute_total(self):
        """Compute the total amounts of the PR."""
        self.amount_total = False
        for order in self:
            order_lines = order.payment_req_ids.filtered(lambda x: x.payment_req_id)
            order.amount_total = sum(order_lines.mapped('sub_total'))

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('payment.req.seq')
        return super(PaymentRequisition, self).create(vals_list)

    def request_payment(self):
        """ Request Assets for each employee"""
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("Please get the request Approved before Confirmation"))
            rec.state = 'request'

    def approve_payment(self):
        "Approve Payment Requisition"
        for rec in self:
            amount = rec.amount_total
            name = rec.employee_id.name
            today = fields.Date.today()
            journal_id = rec.journal_id.id
            debit_account_id = rec.debit_account_id.id
            credit_account_id = rec.account_id.id
            debit_vals = {
                'name': name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': today,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,

            }
            credit_vals = {
                'name': name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': today,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,

            }
            vals = {
                'name': 'Payment Requisition' + ' ' + name,
                'narration': name,
                'ref': rec.name,
                'journal_id': journal_id,
                'date': today,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }
            move = self.env['account.move'].create(vals)
            rec.state = 'approved'

    def cancel_payment(self):
        """ cancel assets for each employee"""
        for rec in self:
            rec.state = 'cancel'


class PaymentRequisitionLine(models.Model):
    _name = 'payment.requisition.line'
    _description = 'Payment Requisition Line'

    payment_req_id = fields.Many2one('hr.payment.requisition')
    sequence = fields.Integer(default=10)
    product_id = fields.Many2one('product.product', string='Particulars')
    qty = fields.Float(string="Unit", default='1.0')
    price_unit = fields.Monetary(string="Rate", readonly=False)
    sub_total = fields.Monetary(string="Amount", compute='_compute_amount_total')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    company_id = fields.Many2one('res.company', string="Company", help='company',
                                 default=lambda self: self.env.user.company_id)

    @api.depends('product_id', 'price_unit', 'qty')
    def _compute_amount_total(self):
        self.sub_total = False
        for rec in self:
            price_total = rec.qty * rec.price_unit
            rec.sub_total = price_total
