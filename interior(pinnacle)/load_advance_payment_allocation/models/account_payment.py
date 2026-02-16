# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class AccountMoveInherit(models.Model):
    _inherit = 'account.payment'

    payment_lines_ids = fields.One2many('payment.allocation.lines', 'payment_id')
    kg_invoice_ids = fields.Many2many('account.move', 'account_move_rel_2', string='Select invoices')
    partner_invoice_id = fields.Many2many('account.move', 'account_move_rel_3', string='Partner Invoice')
    is_full_reconcile = fields.Boolean(default=False, copy=False)



    @api.constrains('payment_lines_ids')
    def check_allocation(self):
        """ setting a validation error for Amount must be greater than equal to total allocated amount """
        tot_allocate = sum(self.payment_lines_ids.mapped('allocated_amount'))
        # if self.env.context.get('direct_creation'):
        if self.amount < tot_allocate:
            raise ValidationError("Amount must be greater than equal to total allocated amount")

    @api.model
    def create(self, vals):
        """ supering save create function button """
        res = super(AccountMoveInherit, self).create(vals)
        if 'payment_lines_ids' in vals.keys():
            lines = vals.get('payment_lines_ids')
            for line in lines:
                alloc = self.env['advance.allocations'].search(
                    [('invoice_id', '=', line[2].get('invoice_line_id')), ('payment_id', '=', res.id)])
                if len(alloc) == 1:
                    alloc.amount = line[2].get('allocated_amount')
                else:
                    env = self.env['advance.allocations'].create(
                        {'type': 'payment', 'payment_id': res.id,
                         'amount': line[2].get('allocated_amount'),
                         'invoice_id': line[2].get('invoice_line_id')
                         })
        return res

    # def write(self, vals):
    #     """ supering save write function button """
    #     if 'payment_lines_ids' in vals.keys():
    #         lines = vals.get('payment_lines_ids')
    #         for line in lines:
    #             # alc_line = self.env['payment.allocation.lines'].browse(line[2])
    #             alc_line = self.env['payment.allocation.lines'].search([
    #                 ('name', '=', line[2]['name']), ('invoice_line_id', '=', line[2]['invoice_line_id'])])
    #             alloc = self.env['advance.allocations'].search(
    #                 [('invoice_id', '=', alc_line.invoice_line_id.id), ('payment_id', '=', self.id)])
    #             if len(alloc) == 1:
    #                 if line[2]:
    #                     alloc.amount = line[2] and line[2].get('allocated_amount')
    #             else:
    #                 if line[2]:
    #                     env = self.env['advance.allocations'].create(
    #                         {'type': 'payment', 'payment_id': self.id, 'amount': line[2].get('allocated_amount'),
    #                          'invoice_id': line[2].get('invoice_line_id')})
    #     return super(AccountMoveInherit, self).write(vals)

    def write(self, vals):
        if 'payment_lines_ids' in vals.keys():
            lines = vals.get('payment_lines_ids')
            for line in lines:
                alc_line = self.env['payment.allocation.lines'].browse(line[1])
                alloc = self.env['advance.allocations'].search(
                    [('invoice_id', '=', alc_line.invoice_line_id.id), ('payment_id', '=', self.id)])
                if len(alloc) == 1:
                    alloc.amount = line[2] and line[2].get('allocated_amount')
                else:
                    env = self.env['advance.allocations'].create(
                        {'type': 'payment', 'payment_id': self.id, 'amount': line[2].get('allocated_amount'),
                         'invoice_id': line[2].get('invoice_line_id')})
        return super(AccountMoveInherit, self).write(vals)

    def action_draft(self):
        """ checking is fully reconcile false """
        self.is_full_reconcile = False
        return super(AccountMoveInherit, self).action_draft()

    def action_post(self):
        """ supering confirm button """
        res = super(AccountMoveInherit, self).action_post()
        tot_allocate = sum(self.payment_lines_ids.mapped('allocated_amount'))
        # if self.env.context.get('direct_creation'):
        self.validate_payment()
        self.is_full_reconcile = True
        for line in self.payment_lines_ids:
            alloc = self.env['advance.allocations'].search(
                [('invoice_id', '=', line.invoice_line_id.id), ('payment_id', '=', self.id)])
            if len(alloc) == 1:
                alloc.amount = line.allocated_amount
            else:
                self.env['advance.allocations'].create(
                    {'type': 'payment', 'payment_id': self.id, 'amount': line.allocated_amount,
                     'invoice_id': line.invoice_line_id.id})
        return res

    @api.onchange('partner_id', 'payment_type')
    def _onchange_partner_invoices(self):
        """ Onchange partner_id and payment_type to get all the invoices of the chosen partner. """
        list = []
        for rec in self:
            if rec.kg_invoice_ids:
                rec.kg_invoice_ids = False
            if rec.partner_id:
                if rec.payment_type == 'inbound':
                    account_move_id = self.env['account.move'].search(
                        [('state', 'not in', ['draft', 'cancel']), ('payment_state', 'in', ['not_paid', 'partial']),
                         ('move_type', '=', 'out_invoice'), ('partner_id', '=', rec.partner_id.id)])
                    if account_move_id:
                        for inv in account_move_id:
                            payment = self.env['advance.allocations'].search(
                                [('invoice_id', '=', inv.id), ('type', '=', 'payment'),
                                 ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                            payment_amount = sum(payment.mapped('amount'))
                            if inv.amount_residual - payment_amount > 0:
                                list.append(inv.id)
                    rec.partner_invoice_id = list
                if rec.payment_type == 'outbound':
                    account_move_id = self.env['account.move'].search(
                        [('state', 'not in', ['draft', 'cancel']), ('payment_state', 'in', ['not_paid', 'partial']),
                         ('move_type', '=', 'in_invoice'), ('partner_id', '=', rec.partner_id.id)])
                    if account_move_id:
                        for inv in account_move_id:
                            payment = self.env['advance.allocations'].search(
                                [('invoice_id', '=', inv.id), ('type', '=', 'payment'),
                                 ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                            payment_amount = sum(payment.mapped('amount'))
                            if inv.amount_residual - payment_amount > 0:
                                list.append(inv.id)
                    rec.partner_invoice_id = list

    @api.onchange('partner_id')
    def default_invoice(self):
        """ onchange partner to load the customer invoices and bills """
        if self.payment_type == 'inbound':
            invoice = self.partner_id.invoice_ids.filtered(
                lambda rec: rec.amount_residual and rec.state == 'posted' and rec.move_type == 'out_invoice')
            self.kg_invoice_ids = False
            for inv in invoice:
                payment = self.env['advance.allocations'].search(
                    [('invoice_id', '=', inv.id), ('type', '=', 'payment'),
                     ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                payment_amount = sum(payment.mapped('amount'))
                unallocated_amount = inv.amount_residual - payment_amount
                if unallocated_amount > 0:
                    self.kg_invoice_ids = [fields.Command.link(inv.id)]
        else:
            bills = self.partner_id.invoice_ids.filtered(
                lambda
                    rec: rec.amount_residual and rec.state == 'posted' and rec.move_type == 'in_invoice')
            self.kg_invoice_ids = False
            for bill in bills:
                payment = self.env['advance.allocations'].search(
                    [('invoice_id', '=', bill.id), ('type', '=', 'payment'),
                     ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                payment_amount = sum(payment.mapped('amount'))
                unallocated_amount = bill.amount_residual - payment_amount
                if unallocated_amount > 0:
                    self.kg_invoice_ids = [fields.Command.link(bill.id)]

    @api.onchange('kg_invoice_ids')
    def _onchange_move_del(self):
        """ onchange invoice_ids to load the customer invoices lines and vendor bills lines """
        data = []
        for rec in self:
            if rec.kg_invoice_ids:
                for i in rec.kg_invoice_ids:
                    val_2 = 0
                    if i._origin.move_type == 'out_invoice':
                        if i._origin.line_ids.filtered(lambda l: l.credit == 0):
                            val_2 = i._origin.line_ids.filtered(lambda l: l.credit == 0)[0].id
                    elif i._origin.move_type == 'in_invoice':
                        if i._origin.line_ids.filtered(lambda l: l.debit == 0):
                            val_2 = i._origin.line_ids.filtered(lambda l: l.debit == 0)[0].id
                    payment = self.env['advance.allocations'].search(
                        [('invoice_id', '=', i._origin.id), ('type', '=', 'payment'),
                         ('payment_state', '=', 'draft'), ('payment_id.is_full_reconcile', '=', False)])
                    allocation_entry = payment
                    payment_amount = sum(payment.mapped('amount'))
                    vals = {
                        'name': i.name,
                        'invoice_date': i.invoice_date,
                        'invoice_date_due': i.invoice_date_due,
                        'amount_total_signed': abs(i.amount_total_signed),
                        # 'amount_residual': abs(i._origin.amount_residual_signed),
                        'allocated_amount': abs(i._origin.amount_residual_signed) - payment_amount,
                        'invoice_line_id': i._origin.id,
                        'inv_line_id': val_2,
                    }
                    data.append((0, 0, vals))
        self.payment_lines_ids = False
        self.write({'payment_lines_ids': data})

    def validate_payment(self):
        """ checking reconcilation """
        for invoice in self.payment_lines_ids:
            deposited_credit = self.move_id.line_ids.filtered(lambda x: x.credit > 0)
            deposited_debit = self.move_id.line_ids.filtered(lambda x: x.debit > 0)
            inv = self.env['account.move'].sudo().search([('name', '=', invoice.name)])

            if self.payment_type == 'inbound':
                debit_move_id = self.env['account.move.line'].sudo().search([('move_id', '=', inv.id),
                                                                             ('account_id.account_type', '=',
                                                                              'asset_receivable')], limit=1)

                credit_move_id = self.env['account.move.line'].sudo().search([('move_id', '=', self.move_id.id),
                                                                              ('account_id.account_type', '=',
                                                                               'asset_receivable')], limit=1)
                if debit_move_id and credit_move_id:
                    if invoice.allocated_amount > 0.00:
                        reconcile_id = self.env['account.partial.reconcile'].sudo().create(
                            {'debit_move_id': debit_move_id.id,
                             'credit_move_id': credit_move_id.id,
                             'amount': invoice.allocated_amount,
                             'debit_amount_currency': invoice.allocated_amount,
                             'credit_amount_currency': invoice.allocated_amount,
                             })
            else:
                # reconcilation Entry for Invoice
                credit_move_id = self.env['account.move.line'].sudo().search([('move_id', '=', inv.id),
                                                                              ('account_id.account_type', '=',
                                                                               'liability_payable')], limit=1)

                debit_move_id = self.env['account.move.line'].sudo().search([('move_id', '=', self.move_id.id),
                                                                             ('account_id.account_type', '=',
                                                                              'liability_payable')], limit=1)
                if debit_move_id and credit_move_id:
                    if invoice.allocated_amount > 0.00:
                        reconcile_id = self.env['account.partial.reconcile'].sudo().create(
                            {'debit_move_id': debit_move_id.id,
                             'credit_move_id': credit_move_id.id,
                             'amount': invoice.allocated_amount,
                             'debit_amount_currency': invoice.allocated_amount,
                             'credit_amount_currency': invoice.allocated_amount,
                             })

    def action_open_payment_wizard(self):
        """ wizard action """
        payment_vals = []
        partner = False
        def_id = False
        company = False
        inv_vals = []
        for data in self:
            if partner != data.partner_id.id and partner != False:
                raise ValidationError(_('Selected Payments are of different Partners'))
            if data.is_reconciled:
                raise ValidationError(_('Already Reconciled'))
            val_1 = 0
            for line in self.line_ids:
                # Exta condition added (inbound/outbound)
                if self.payment_type == 'inbound':
                    if line.debit == 0:
                        val_1 = line.id
                if self.payment_type == 'outbound':
                    if line.credit == 0:
                        val_1 = line.id
            debit = self.env['account.partial.reconcile'].search([('credit_move_id', '=', val_1)])
            amount_bal = 0
            for val in debit:
                amount_bal += val.debit_amount_currency
            payment_vals.append({
                'name': data.name,
                'date': data.date,
                'memo': data.ref,
                'move_line_id': val_1,
                'amount': data.amount if not debit else data.amount - amount_bal})

            partner = data.partner_id.id
            def_id = data.id
            company = data.company_id.id
            invoice = self.env['account.move'].search([('partner_id', '=', data.partner_id.id),
                                                       ('payment_state', 'in', ['partial', 'not_paid', 'in_payment']),
                                                       ('amount_residual', '!=', 0.0), ('state', 'in', ['posted'])])
            for inv in invoice:
                val_2 = 0
                if inv.move_type == 'out_invoice':
                    if inv.line_ids.filtered(lambda l: l.credit == 0):
                        val_2 = inv.line_ids.filtered(lambda l: l.credit == 0)[0].id
                elif inv.move_type == 'in_invoice':
                    if inv.line_ids.filtered(lambda l: l.debit == 0):
                        val_2 = inv.line_ids.filtered(lambda l: l.debit == 0)[0].id
                inv_vals.append({'inv_amount': inv.amount_total,
                                 'name': inv.name,
                                 'inv_date': inv.invoice_date,
                                 'move_line_id': val_2,
                                 'date_due': inv.invoice_date_due,
                                 'inv_unallocated_amount': inv.amount_residual,
                                 })
        return {
            'name': 'Payment',
            'res_model': 'payment.allocation.wizard',
            'type': 'ir.actions.act_window',
            'context': {'default_partner_id': partner,
                        'default_payment_id': def_id,
                        'default_payment_type': data.payment_type,
                        'default_balnc_paymnt_amnt': data.amount if not debit else data.amount - amount_bal,
                        'default_payment_allocation_ids': payment_vals,
                        'default_invoice_allocation_ids': inv_vals,
                        'default_company_id': company,

                        },
            'view_type': 'form',
            'view_mode': 'form,list',
            'target': 'new'}
