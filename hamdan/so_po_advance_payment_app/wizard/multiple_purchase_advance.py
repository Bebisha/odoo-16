# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class MultiplePurchaseAdvancePayment(models.TransientModel):
    _name = 'multiple.purchase.advance.payment'
    _description = "Multiple Purchase Advance Payment"

    partner_id = fields.Many2one('res.partner', string="Partner", required=True)
    journal_id = fields.Many2one('account.journal', string="Payment (Journal)", required=True,
                                 domain="['|',('type', '=', 'cash') , ('type', '=', 'bank')]")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
    advance_amount = fields.Monetary('Total Advance Amount', required=True)
    payment_date = fields.Datetime(string="Payment Date", default=lambda self: fields.Datetime.now())

    purchase_order_ids = fields.One2many('multiple.purchase.order.lines', 'multiple_po_id')
    journal_type = fields.Selection(related='journal_id.type')
    payment_type = fields.Selection([
        ('manual', 'Manual'),
        ('pdc', 'PDC'),
        ('cheque', 'Cheque'),
    ], default="manual", required='1')
    payment_method_line_id = fields.Many2one('account.payment.method.line',
                                             domain="[('id', 'in', available_payment_method_line_ids)]", readonly=False,
                                             compute='_compute_payment_method_line_id',
                                             store=True, copy=False,
                                             required=True,
                                             string="Payment Mode")
    cheque_payee_name = fields.Char('Payee Name')
    cheque_leaf_no = fields.Many2one('cheque.leaf.line', domain="[('status', '=', 'draft')]", string="Cheque No.")
    cheque_series = fields.Many2one('cheque.leaf', string="Cheque Book")
    available_payment_method_line_ids = fields.Many2many('account.payment.method.line',
                                                         compute='_compute_payment_method_line_fields')
    payment_method_code = fields.Char(related='payment_method_line_id.code')
    payment_method_id = fields.Many2one(
        related='payment_method_line_id.payment_method_id',
        string="Method",
        store=True
    )
    cheque_transaction_date = fields.Date(string="Cheque Date")
    pdc_cdc = fields.Selection([('pdc', 'PDC'), ('cdc', 'CDC')], string="Check Type")
    is_allocate_exist_payment = fields.Boolean(string="Allocate Existing Payment")
    payment_id = fields.Many2one('account.payment', string="Payment")

    @api.depends('available_payment_method_line_ids')
    def _compute_payment_method_line_id(self):
        ''' Compute the 'payment_method_line_id' field.
        This field is not computed in '_compute_payment_method_line_fields' because it's a stored editable one.
        '''
        for pay in self:
            available_payment_method_lines = pay.available_payment_method_line_ids

            # Select the first available one by default.
            if pay.payment_method_line_id in available_payment_method_lines:
                pay.payment_method_line_id = pay.payment_method_line_id
            elif available_payment_method_lines:
                pay.payment_method_line_id = available_payment_method_lines[0]._origin
            else:
                pay.payment_method_line_id = False

    @api.depends('payment_type', 'journal_id', 'currency_id')
    def _compute_payment_method_line_fields(self):
        for pay in self:
            pay.available_payment_method_line_ids = pay.journal_id._get_available_payment_method_lines(pay.payment_type)
            to_exclude = pay._get_payment_method_codes_to_exclude()
            if to_exclude:
                pay.available_payment_method_line_ids = pay.available_payment_method_line_ids.filtered(
                    lambda x: x.code not in to_exclude)

    def _get_payment_method_codes_to_exclude(self):
        # can be overriden to exclude payment methods based on the payment characteristics
        self.ensure_one()
        return []

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id:
            po_id = self.env['purchase.order'].search(
                [('partner_id', '=', self.partner_id.id), ('state', '=', 'purchase'), ('invoice_status', 'in', ['no'])])
            po_lines = [(5, 0, 0)]
            for rec in po_id:
                if rec.remaining_amount > 0:
                    po_lines.append((0, 0, {
                        "purchase_order_id": rec.id,
                        "po_name": rec.name,
                    }))
            self.write({'purchase_order_ids': po_lines})

    @api.onchange('cheque_series')
    def _onchange_cheque_series(self):
        available_cheque_leaf = []
        if self.cheque_series:
            available_cheque_leaf = self.cheque_series.cheque_leaf_line_ids.filtered(lambda x: x.status == 'draft').ids
        return {
            'domain': {
                'cheque_leaf_no': [
                    ('id', 'in', available_cheque_leaf)
                ]
            }
        }

    @api.onchange('payment_id')
    def _onchange_payment_id(self):
        for rec in self:
            journal = rec.payment_id.journal_id.id
            payment_method_line_id = rec.payment_id.payment_method_line_id.id
            pdc_cdc = rec.payment_id.pdc_cdc
            cheque_series = rec.payment_id.cheque_series.id
            cheque_leaf_no = rec.payment_id.cheque_leaf_no.id
            cheque_transaction_date = rec.payment_id.cheque_transaction_date
            cheque_payee_name = rec.payment_id.cheque_payee_name
            advance_amount = rec.payment_id.amount
            rec.update({
                'journal_id': journal,
                'payment_method_line_id': payment_method_line_id,
                'pdc_cdc': pdc_cdc,
                'cheque_series': cheque_series,
                'cheque_leaf_no': cheque_leaf_no,
                'cheque_transaction_date': cheque_transaction_date,
                'cheque_payee_name': cheque_payee_name,
                'advance_amount': advance_amount,

            })

    def multi_purchase_advance_payment(self):
        if self.purchase_order_ids:
            if sum(self.purchase_order_ids.mapped('amount')) != self.advance_amount:
                raise UserError(
                    _("You cannot pay more than the total Advance received or have balance in the Total Advance "
                      "received after allocating to purchase orders"))

            payment_obj = self.env['account.payment'].sudo()
            payment_data = False
            account_payment_id = False
            if self.is_allocate_exist_payment:
                account_payment_id = self.payment_id

            else:
                payment_data = {
                    'currency_id': self.currency_id.id,
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'partner_id': self.partner_id.id,
                    'amount': self.advance_amount,
                    'journal_id': self.journal_id.id,
                    'date': self.payment_date,
                    'ref': '',
                    'payment_method_id': self.payment_method_id.id,
                    'check_advance_payment': True,
                    'payment_method_line_id': self.payment_method_line_id.id,
                    'cheque_series': self.cheque_series.id,
                    'cheque_leaf_no': self.cheque_leaf_no.id,
                    'cheque_payee_name': self.cheque_payee_name,
                    'cheque_transaction_date': self.cheque_transaction_date,
                    'pdc_cdc': self.pdc_cdc,
                    'destination_account_id': self.env.company.adv_account_creditors_id.id
                }

                account_payment_id = payment_obj.create(payment_data)
                account_payment_id.with_context(check_advance_payment=True).action_post()

            for rec in self.purchase_order_ids:
                if rec.amount > rec.po_amount:
                    raise UserError(
                        _("Advance Amount is greater than the Total amount for '%s'") % (rec.purchase_order_id.name))
                # if not rec.purchase_order_id.partner_id.property_account_receivable_id or not rec.purchase_order_id.partner_id.property_account_paybale_id:
                #     raise UserError(_("Configure the Account Payable and receivable for Partner"))
                adv_id = rec.env['purchase.advance.payment'].create({
                    'name': rec.purchase_order_id.name,
                    'total_amount': rec.po_amount,
                    'advance_amount': rec.amount,
                    'journal_id': self.journal_id.id,
                    'purchase_id': rec.purchase_order_id.id,
                    'currency_id': self.currency_id.id,
                    'payment_date': self.payment_date,
                    'partner_id': self.partner_id.id,
                    'payment_method_line_id': self.payment_method_line_id.id,
                    'cheque_series': self.cheque_series.id,
                    'cheque_leaf_no': self.cheque_leaf_no.id,
                    'cheque_payee_name': self.cheque_payee_name
                })
                if rec.amount > 0:
                    adv_id.gen_purchase_advance_payment(account_payment_id)
            if self.purchase_order_ids:
                allocated_po = self.purchase_order_ids.filtered(lambda x: x.amount > 0).mapped('purchase_order_id')
                account_payment_id.write({'advance_paid_pod_ids': [(6, 0, allocated_po.ids)]})
        else:
            raise UserError(_("The selected Partner doesn't have an approved Purchase Order"))


class KgPurchaseOrders(models.TransientModel):
    _name = 'multiple.purchase.order.lines'
    _description = "Multiple Purchase Advance Payment lines"

    multiple_po_id = fields.Many2one('multiple.purchase.advance.payment', "Multiple PO")
    purchase_order_id = fields.Many2one('purchase.order', "Name")
    po_amount = fields.Monetary('Total', related='purchase_order_id.remaining_amount')
    po_name = fields.Char("Purchase Order")
    amount = fields.Monetary('Advance Amount')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.user.company_id.currency_id)
