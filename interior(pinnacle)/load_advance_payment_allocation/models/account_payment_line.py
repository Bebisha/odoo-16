# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class PaymentAllocationLines(models.TransientModel):
    """ creating a model for payment.allocation.lines to load the customer invoice lines """
    _name = "payment.allocation.lines"
    _description = 'Allocation Lines'

    payment_id = fields.Many2one('account.payment')
    name = fields.Char(string='Invoice Number')
    currency_id = fields.Many2one(
        'res.currency', string="Currency", default=lambda self: self.env.company.currency_id)
    invoice_date = fields.Date(string='Invoice Date')
    invoice_date_due = fields.Date(string='Due Date')
    amount_total_signed = fields.Monetary(string='Invoice Amount')
    amount_residual = fields.Monetary(string='Due Amount',compute='compute_paid')
    allocated_amount = fields.Float('Allocated Amount')
    invoice_line_id = fields.Many2one('account.move', "Invoice Id")
    inv_line_id = fields.Many2one('account.move.line', "Invoice Line Id")
    alrdy_allocated = fields.Float('Already Allocated Amount', compute='get_alrdy_allocated')
    allocation_ids = fields.Many2many('advance.allocations', compute='get_alrdy_allocated')
    amount_paid = fields.Monetary(string='Paid Amount', compute='compute_paid')
    total_lpo_val = fields.Monetary(string='Total LPO', compute='get_alrdy_allocated')

    @api.depends('amount_total_signed', 'amount_residual')
    def compute_paid(self):
        for rec in self:
            source_orders = rec.invoice_line_id.line_ids.purchase_line_id.order_id
            if len(source_orders) == 1:
                amount_paid = 0
                for bill in source_orders.invoice_ids:
                    amount_paid += bill.amount_total - bill.amount_residual
                rec.amount_paid = amount_paid
                if rec.payment_id.state != 'posted':
                    rec.amount_residual = rec.total_lpo_val - (
                            rec.amount_total_signed + rec.amount_paid) if rec.total_lpo_val - (
                            rec.amount_total_signed + rec.amount_paid) > 0 else 0
                else:
                    rec.amount_residual = rec.total_lpo_val - (
                            rec.amount_paid) if rec.total_lpo_val - (rec.amount_paid) > 0 else 0
            else:
                rec.amount_paid = rec.amount_total_signed - rec.amount_residual
                rec.amount_residual = rec.invoice_line_id.amount_residual_signed

    @api.constrains('allocated_amount')
    def check_allocated_amount(self):
        """ setting a validation error for Allocated amount must be less than or equal to due amount"""
        for rec in self:
            source_orders = rec.invoice_line_id.line_ids.purchase_line_id.order_id
            if len(source_orders) == 0:
                if rec.allocated_amount > rec.amount_residual:
                    raise ValidationError("Allocated amount must be less than or equal to due amount")

    @api.depends('invoice_line_id')
    def get_alrdy_allocated(self):
        """ compute function to get the already allocated amount """
        for rec in self:
            source_orders = rec.invoice_line_id.line_ids.purchase_line_id.order_id
            if len(source_orders) == 1:
                rec.total_lpo_val = source_orders.amount_total
            else:
                rec.total_lpo_val = 0.00
            payment = self.env['advance.allocations'].search(
                [('invoice_id', '=', rec.invoice_line_id.id), ('type', '=', 'payment'),
                 ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
            allocation_entry = payment
            rec.allocation_ids = [(6, 0, allocation_entry.ids)]
            rec.alrdy_allocated = abs(sum(rec.allocation_ids.mapped('amount')))
