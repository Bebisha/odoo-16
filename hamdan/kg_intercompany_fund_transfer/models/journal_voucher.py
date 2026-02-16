from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class JournalVoucher(models.Model):
    _name = 'journal.voucher'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Journal Voucher"

    @api.depends('line_id.amount')
    def _compute_amount(self):
        round_curr = self.currency_id.round
        self.amount = sum(round_curr(line.amount) for line in self.line_id)

    name = fields.Char(string='Journal ID', required=True, copy=False, readonly=True,
                       index=True, default=lambda self: _('New'))
    move_id = fields.Many2one('account.move', 'Journal entry', readonly=True, tracking=True, copy=False)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', 'Currency', related='company_id.currency_id', tracking=True)
    journal_id = fields.Many2one('account.journal', 'Journal', tracking=True)
    account_id = fields.Many2one('account.account', 'Account', tracking=True)
    date = fields.Date('Date', default=fields.Date.today(), tracking=True)
    # type = fields.Selection([('income', 'Income/Receipt'), ('expense', 'Expense/Payment')], 'Type',default='income')
    state = fields.Selection([('draft', 'Draft'), ('post', 'Post'), ('cancel', 'Cancelled')], 'State', default='draft',
                             tracking=True)
    note = fields.Text('Note', tracking=True)
    line_id = fields.One2many('journal.voucher.line', 'voucher_id', 'Move Lines', copy=True)
    amount = fields.Monetary('Total Amount', readonly=True, store=True, tracking=True,
                             compute='_compute_amount', )
    cheq_no = fields.Char('Cheque No')
    journal_type = fields.Selection(related='journal_id.type')
    payment_type = fields.Selection([
        ('manual', 'Manual'),
        ('pdc', 'PDC'),
        ('cheque', 'Cheque'),
    ], default="manual", required='1')
    recipt_payment = fields.Selection([
        ('receipt', 'Receipt'),
        ('payment', 'Payment'),
    ], default="receipt", required=True, string="Type")
    pdc_date = fields.Date('PDC Date', default=fields.Date.today(), tracking=True)
    pdc_cleared = fields.Boolean('PDC Cleared', tracking=True, default=False)
    heading = fields.Char(string="Heading", compute="_get_heading")
    partner_id = fields.Many2one('res.partner', string="Customer")
    ref = fields.Char(string="Memo", required=True)
    fund_transfer_ids = fields.One2many('fund.transfer.lines', 'journal_voucher_id',
                                        string='Inter-company Fund Transfer')
    inter_move_ids = fields.Many2many('account.move', string='Inter-Company Entries', copy=False)
    is_petty_cash = fields.Boolean('Petty Cash')
    supplier_invoice = fields.Char()
    invoice_date = fields.Date()
    bp_description = fields.Char()
    related_account_id = fields.Many2one('account.account', string="Related Account",
                                         related='company_id.related_account_id',
                                         domain="[('deprecated', '=', False), ('account_type', '=', 'asset_cash')]",
                                         help="This account will be used for inter-company fund transfer",
                                         required=False, company_dependent=True, readonly=False)

    operation_total_tax = fields.Monetary(compute="compute_totals", string="Total Tax")
    operation_total_amount = fields.Monetary(compute="compute_totals", string="Total Amount")
    operation_total_untaxed = fields.Monetary(compute="compute_totals", string="Total Untaxed")
    is_intercompany_transfer = fields.Boolean("Is Inter-Company Transfer")
    payment_method_line_id = fields.Many2one('account.payment.method.line',
                                             domain="[('id', 'in', available_payment_method_line_ids)]", readonly=False,
                                             compute='_compute_payment_method_line_id',
                                             store=True, copy=False,
                                             string="Payment Mode")
    cheque_payee_name = fields.Char('Payee Name')
    cheque_leaf_no = fields.Many2one('cheque.leaf.line', string="Cheque No.", tracking=True)
    cheque_series = fields.Many2one('cheque.leaf', string="Cheque Book", domain=[('state', '=', 'confirm')])
    available_payment_method_line_ids = fields.Many2many('account.payment.method.line',
                                                         compute='_compute_payment_method_line_fields')
    payment_method_code = fields.Char(related='payment_method_line_id.code')
    cheque_transaction_date = fields.Date(string="Cheque Date")


    @api.depends('payment_type', 'journal_id', 'currency_id')
    def _compute_payment_method_line_fields(self):
        for pay in self:
            pay.available_payment_method_line_ids = pay.journal_id._get_available_payment_method_lines(pay.payment_type)
            to_exclude = pay._get_payment_method_codes_to_exclude()
            if to_exclude:
                pay.available_payment_method_line_ids = pay.available_payment_method_line_ids.filtered(
                    lambda x: x.code not in to_exclude)

    @api.onchange('cheque_series')
    def _onchange_cheque_series(self):
        available_cheque_leaf = []
        if self.cheque_series:
            available_cheque_leaf = self.cheque_series.cheque_leaf_line_ids.filtered(
                lambda x: x.status == 'draft' and x.cheque_leaf_line_id.state == 'confirm').ids
        return {
            'domain': {
                'cheque_leaf_no': [
                    ('id', 'in', available_cheque_leaf)
                ]
            }
        }
    def _get_payment_method_codes_to_exclude(self):
        # can be overriden to exclude payment methods based on the payment characteristics
        self.ensure_one()
        return []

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

    @api.onchange('line_id', 'line_id.amount', 'line_id.tax_ids')
    def compute_totals(self):
        for rec in self:
            rec.operation_total_amount = sum(rec.line_id.mapped('sub_total'))
            rec.operation_total_tax = sum(rec.line_id.mapped('tax_amount'))
            rec.operation_total_untaxed = rec.operation_total_amount - rec.operation_total_tax

    def _get_default_branch(self):
        if len(self.env.user.branch_ids) == 1:
            branch = self.env.user.branch_id
            return branch
        return False

    def _get_branch_domain(self):
        """methode to get branch domain"""
        company = self.env.company
        branch_ids = self.env.user.branch_ids
        branch = branch_ids.filtered(
            lambda branch: branch.company_id == company)
        return [('id', 'in', branch.ids)]

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                readonly=False,
                                default=_get_default_branch,
                                domain=_get_branch_domain)

    @api.onchange('is_petty_cash')
    def onchange_petty_cash(self):
        if self.is_petty_cash:
            domain = {
                'domain': {
                    'journal_id': [
                        ('is_petty_cash', '=', True)
                    ]
                }
            }
            return domain

    def _get_heading(self):
        for each in self:
            if each.journal_type == 'bank' and each.payment_type == 'manual' and each.recipt_payment == 'receipt':
                each.heading = 'Bank Receipt Voucher'
            elif each.journal_type == 'bank' and each.payment_type == 'manual' and each.recipt_payment == 'payment':
                each.heading = 'Bank Payment Voucher'
            elif each.journal_type == 'bank' and each.payment_type == 'pdc' and each.recipt_payment == 'receipt':
                each.heading = 'PDC Receipt Voucher'
            elif each.journal_type == 'bank' and each.payment_type == 'pdc' and each.recipt_payment == 'payment':
                each.heading = 'PDC Payment Voucher'
            elif each.journal_type == 'bank' and each.payment_type == 'cheque' and each.recipt_payment == 'receipt':
                each.heading = 'Bank Receipt Voucher'
            elif each.journal_type == 'bank' and each.payment_type == 'cheque' and each.recipt_payment == 'payment':
                each.heading = 'Bank Payment Voucher'
            elif each.journal_type == 'cash' and each.recipt_payment == 'receipt':
                each.heading = 'Cash Receipt Voucher'
            elif each.journal_type == 'cash' and each.recipt_payment == 'payment':
                each.heading = 'Cash Payment Voucher'
            else:
                each.heading = 'Journal Voucher'

    @api.onchange('journal_id', 'type')
    def onchange_journal_type(self):
        for rec in self:
            if rec.journal_id:
                rec.account_id = rec.journal_id.default_account_id and rec.journal_id.default_account_id.id or False

    @api.model_create_multi
    def create(self, vals_list):
        # overriding the create method to add the sequence
        for vals in vals_list:
            company = self.env.company
            if company.dunlop:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('dlp.journal.voucher') or _('New')
            elif company.head_quarters:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('hq.journal.voucher') or _('New')
            elif company.travel_tourism:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('travel.journal.voucher') or _('New')
            elif company.transport:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('transport.journal.voucher') or _('New')
            else:
                if vals.get('name', _('New')) == _('New'):
                    vals['name'] = self.env['ir.sequence'].next_by_code('journal.voucher') or _('New')
        return super(JournalVoucher, self).create(vals_list)

    def view_inter_company_entry(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Inter-Company Entries',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.inter_move_ids.ids)],
        }

    def button_post(self):
        move_obj = self.env['account.move'].sudo()
        voucher_amount = 0
        for order in self:
            if order.payment_type == 'pdc' and not order.pdc_cleared:
                raise ValidationError('Sorry..PDC should be cleared to post the voucher')
            else:
                if order.cheque_leaf_no.status:
                    order.cheque_leaf_no.status = 'issued'
                company = self.env['res.company'].browse(self._context.get('company_id')) or self.env.company
                values = []
                for data in order.line_id:
                    if order.is_petty_cash and not data.label:
                        raise UserError("Enter a Valid Petty cash line Description")
                    if order.is_petty_cash and not data.supplier_invoice:
                        raise UserError("Select a Valid supplier Invoice")
                    if order.is_petty_cash and not data.invoice_date:
                        raise UserError("Choose a Valid Invoice Date")
                    label = data.label
                    if data.supplier_invoice or data.invoice_date:
                        label = '[' + data.supplier_invoice + '- ' + str(
                            data.invoice_date.strftime('%d-%m-%Y')) + ']' + '\n' + data.label
                    tax_vals = []
                    tax_amount = 0
                    if data.tax_ids:
                        for i in data.tax_ids:
                            if i.type_tax_use == 'sale':
                                tax_repartition_lines = i.invoice_repartition_line_ids.filtered(
                                    lambda x: x.repartition_type == 'tax')
                                for line in tax_repartition_lines:
                                    if not line.account_id:
                                        raise UserError("Please configure tax account in tax configuration !")
                                    tax_amt = ((data.amount * i.amount) / 100) * line.factor_percent / 100
                                    if order.recipt_payment == 'receipt':
                                        tax_val = ({
                                            'account_id': line.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': i.name,
                                            'credit': tax_amt,
                                            'debit': 0
                                        })
                                        tax_ret_val = ({
                                            'account_id': order.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': label + '\n' + i.name,
                                            'credit': 0,
                                            'debit': tax_amt
                                        })

                                    else:
                                        tax_val = ({
                                            'account_id': line.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': i.name,
                                            'debit': tax_amt,
                                            'credit': 0
                                        })
                                        tax_ret_val = ({
                                            'account_id': order.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': label + '\n' + i.name,
                                            'credit': tax_amt,
                                            'debit': 0,
                                        })
                                    tax_vals.append((0, 0, tax_val))
                                    tax_vals.append((0, 0, tax_ret_val))
                                    tax_amount += tax_amt
                            elif i.type_tax_use == 'purchase':
                                tax_repartition_lines = i.invoice_repartition_line_ids.filtered(
                                    lambda x: x.repartition_type == 'tax')
                                for line in tax_repartition_lines:
                                    if not line.account_id:
                                        raise UserError("Please configure tax account in tax configuration !")
                                    tax_amt = ((data.amount * i.amount) / 100) * line.factor_percent / 100
                                    if order.recipt_payment == 'receipt':
                                        tax_val = ({
                                            'account_id': line.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': i.name,
                                            'debit': 0,
                                            'credit': tax_amt
                                        })
                                        tax_ret_val = ({
                                            'account_id': order.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': label + '\n' + i.name,
                                            'credit': 0,
                                            'debit': tax_amt,
                                        })
                                    else:
                                        tax_val = ({
                                            'account_id': line.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': i.name,
                                            'credit': 0,
                                            'debit': tax_amt
                                        })
                                        tax_ret_val = ({
                                            'account_id': order.account_id.id,
                                            'partner_id': data.partner_id.id,
                                            'name': label + '\n' + i.name,
                                            'credit': tax_amt,
                                            'debit': 0,
                                        })
                                    tax_vals.append((0, 0, tax_val))
                                    tax_vals.append((0, 0, tax_ret_val))
                                    # tax_amount += tax_amt

                    if order.recipt_payment == 'receipt':
                        val = {
                            'account_id': data.account_id.id,
                            'partner_id': data.partner_id.id or False,
                            'name': label,
                            'debit': 0,
                            'credit': data.amount,
                            'analytic_distribution': data.analytic_distribution,
                        }
                        values.append((0, 0, val))
                        l1 = {
                            'account_id': order.account_id.id,
                            'partner_id': data.partner_id.id or False,
                            'name': label,
                            'credit': 0,
                            'debit': data.amount,
                        }
                        values.append((0, 0, l1))
                        # tax_rtn_val = {
                        #     'account_id': order.account_id.id,
                        #     'partner_id': data.partner_id.id or False,
                        #     'name': 'Vat',
                        #     'credit': 0,
                        #     'debit': tax_amount,
                        # }
                        # values.append((0, 0, tax_rtn_val))
                    elif order.recipt_payment == 'payment':
                        val = {
                            'account_id': data.account_id.id,
                            'partner_id': data.partner_id.id or False,
                            'name': label,
                            'credit': 0,
                            'debit': data.amount,
                            'analytic_distribution': data.analytic_distribution,
                        }
                        values.append((0, 0, val))
                        l2 = {
                            'account_id': order.account_id.id,
                            'partner_id': data.partner_id.id or False,
                            'name': label,
                            'debit': 0,
                            'credit': data.amount,
                        }
                        values.append((0, 0, l2))
                        # tax_rtn_val = {
                        #     'account_id': order.account_id.id,
                        #     'partner_id': data.partner_id.id or False,
                        #     'name': 'Vat',
                        #     'credit': 0,
                        #     'debit': tax_amount,
                        # }
                        # values.append((0, 0, tax_rtn_val))
                    if tax_vals:
                        for t in tax_vals:
                            values.append(t)
                        # l1 = {
                        #         'account_id': order.account_id.id,
                        #         'partner_id': order.partner_id.id or False,
                        #         'name': order.ref,
                        #         'credit': 0,
                        #         'debit': tax_amount,
                        #     }
                        # values.append((0, 0, l1))

                # if order.recipt_payment == 'receipt' and tax_amount:
                #     l1 = {
                #         'account_id': order.account_id.id,
                #         'partner_id': order.partner_id.id or False,
                #         'name': 'Vat',
                #         'credit': 0,
                #         'debit': tax_amount,
                #     }
                #     values.append((0, 0, l1))
                #
                # elif order.recipt_payment == 'payment' and tax_amount:
                #     l2 = {
                #         'account_id': order.account_id.id,
                #         'partner_id': order.partner_id.id or False,
                #         'name': 'Vat',
                #         'debit': 0,
                #         'credit': tax_amount,
                #     }
                #     values.append((0, 0, l2))
                if order.move_id:
                    self.env['account.move.line'].search([('move_id', '=', order.move_id.id)]).sudo().unlink()
                    order.move_id.line_ids = values
                    order.move_id.action_post()
                    if order.is_intercompany_transfer:
                        order.move_id.message_post(
                            body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
                    order.state = 'post'
                else:
                    vals = {
                        'move_type': 'entry',
                        'currency_id': order.currency_id.id,
                        'date': order.date,
                        'journal_id': order.journal_id.id,
                        'ref': order.ref,
                        'branch_id': order.branch_id.id,
                        'line_ids': values,
                    }
                    result = self.env['account.move'].create(vals)
                    result.action_post()
                    if order.is_intercompany_transfer:
                        result.message_post(
                            body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
                    order.move_id = result.id
                    order.state = 'post'

            if self.is_intercompany_transfer and self.fund_transfer_ids:
                if self.payment_type == 'receipt':
                    ib_debit_vals = {
                        'name': self.name + '  - ' + self.ref,
                        'account_id': self.partner_id.property_account_receivable_id.id,
                        'journal_id': self.journal_id.id,
                        'partner_id': self.partner_id.id,
                        'date': self.date,
                        'debit': 0,
                        'credit': sum(order.line_id.mapped('amount')),
                    }
                    ib_credit_vals = {
                        'name': self.name + '  - ' + self.ref,
                        'account_id': self.journal_id.default_account_id.id,
                        'partner_id': self.partner_id.id,
                        'journal_id': self.journal_id.id,
                        'date': self.date,
                        'debit': sum(order.line_id.mapped('amount')),
                        'credit': 0,
                    }
                    vals = {
                        'ref': self.name + '  - ' + self.ref,
                        'journal_id': self.company_id.journal_id.id,
                        'date': self.date,
                        'line_ids': [(0, 0, ib_debit_vals), (0, 0, ib_credit_vals)]
                    }
                    inbound_move = self.env['account.move'].create(vals)
                    self.inter_move_ids |= inbound_move
                    inbound_move.message_post(
                        body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
                    ib_val_lst = []
                    ib_credit_vals = {
                        'name': self.name + '  - ' + self.ref,
                        'account_id': self.partner_id.property_account_receivable_id.id,
                        'journal_id': self.journal_id.id,
                        'partner_id': self.partner_id.id,
                        'date': self.date,
                        'debit': sum(self.fund_transfer_ids.mapped('amount')),
                        'credit': 0,
                    }
                    ib_val_lst.append((0, 0, ib_credit_vals))
                    for fund in self.fund_transfer_ids:
                        ib_debit_vals = {
                            'name': self.name + '  - ' + fund.description,
                            'account_id': fund.related_account_id.id if fund.related_account_id.id else fund.company_id.related_account_id.id,
                            'journal_id': self.journal_id.id,
                            'partner_id': fund.company_id.partner_id.id,
                            'date': self.date,
                            'debit': 0,
                            'credit': fund.amount,
                        }
                        ib_val_lst.append((0, 0, ib_debit_vals))
                        # Entries in particular entity
                        ib_debit_comp_vals = {
                            'name': self.ref + " - " + fund.description,
                            'account_id': fund.company_id.with_company(fund.company_id.id).related_account_id.id,
                            'partner_id': self.company_id.partner_id.id,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': self.date,
                            'debit': fund.amount,
                            'credit': 0,
                            'company_id': fund.company_id.id,
                        }
                        ib_credit_comp_vals = {
                            'name': self.ref + '  - ' + fund.description,
                            'partner_id': fund.partner_id.id,
                            'account_id': fund.company_account_id.with_company(fund.company_id.id).account_id.id,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': self.date,
                            'debit': 0,
                            'credit': fund.amount,
                            'company_id': fund.company_id.id,
                        }
                        comp_vals = {
                            'ref': self.ref + '  - ' + fund.description,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': self.date,
                            'company_id': fund.company_id.id,
                            'line_ids': [(0, 0, ib_debit_comp_vals), (0, 0, ib_credit_comp_vals)]
                        }
                        ib_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(comp_vals)
                        self.inter_move_ids |= ib_company_move
                        ib_company_move.message_post(
                            subject="Inter-Company Transaction - %s" % self.name,
                            body="Move created for %s from %s " % (fund.company_account_id.name, company.name))
                    ib_entity_vals = {
                        'ref': self.name + '  - ' + self.ref,
                        'journal_id': self.company_id.journal_id.id,
                        'date': self.date,
                        'line_ids': ib_val_lst
                    }
                    inbound_entity_move = move_obj.create(ib_entity_vals)
                    self.inter_move_ids |= inbound_entity_move
                    inbound_entity_move.message_post(
                        body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
                else:
                    if self.recipt_payment == 'payment':
                        for line in self.line_id:
                            line_ids = []
                            for fund_transfer in order.fund_transfer_ids:
                                ob_debit_vals_1 = {
                                    'name': self.ref,
                                    'account_id': fund_transfer.company_id.with_company(self.company_id).related_account_id.id,
                                    'partner_id': line.partner_id.id if line.partner_id else self.partner_id.id,
                                    'debit': fund_transfer.amount,
                                    'credit': 0,
                                }
                                line_ids.append((0, 0, ob_debit_vals_1))
                            ob_credit_vals_2 = {
                                'name': self.ref,
                                # 'account_id': self.partner_id.property_account_payable_id.id,
                                'account_id': line.account_id.id,
                                'partner_id': line.partner_id.id if line.partner_id else self.partner_id.id,
                                'debit': 0,
                                'credit': sum(order.fund_transfer_ids.mapped('amount')),
                            }
                            line_ids.append((0, 0, ob_credit_vals_2))
                            vals = {
                                'ref': self.name + '  - ' + self.ref,
                                'journal_id': self.company_id.journal_id.id,
                                'date': self.date,
                                'line_ids': line_ids
                            }
                            outbound_move = move_obj.with_context(company_id=self.company_id.id).sudo().create(vals)
                            self.inter_move_ids |= outbound_move
                            outbound_move.action_post()
                            outbound_move.message_post(
                                body="Move created from an Inter company payment %s from %s" % (
                                    self.name, self.company_id.name))
                    else:
                        ob_debit_vals_1 = {
                            'name': self.ref,
                            'account_id': self.company_id.related_account_id.id,
                            'partner_id': self.partner_id.id,
                            'debit': sum(order.fund_transfer_ids.mapped('amount')),
                            'credit': 0,
                        }
                        ob_credit_vals_2 = {
                            'name': self.ref,
                            'account_id': self.partner_id.property_account_payable_id.id,
                            'partner_id': self.partner_id.id,
                            'debit': 0,
                            'credit': sum(order.fund_transfer_ids.mapped('amount')),
                        }
                        vals = {
                            'ref': self.name + '  - ' + self.ref,
                            'journal_id': self.company_id.journal_id.id,
                            'date': self.date,
                            'line_ids': [(0, 0, ob_debit_vals_1), (0, 0, ob_credit_vals_2)]
                        }
                        outbound_move = move_obj.with_context(company_id=self.company_id.id).sudo().create(vals)
                        self.inter_move_ids |= outbound_move
                        outbound_move.action_post()
                        print(outbound_move.name,"iiiiiiiiiiiiii1111")
                        outbound_move.message_post(
                            body="Move created from an Inter company payment %s from %s" % (
                                self.name, self.company_id.name))

                    for fund in self.fund_transfer_ids:
                        ob_debit_comp_vals = {
                            'name': self.ref + " - " + fund.description,
                            'account_id': self.company_id.with_company(fund.company_id.id).related_account_id.id,
                            'partner_id': self.company_id.partner_id.id,
                            'debit': 0,
                            'credit': fund.amount,
                            'company_id': fund.company_id.id,
                        }
                        ob_credit_comp_vals = {
                            'name': self.ref + '  - ' + fund.description,
                            'partner_id': fund.partner_id.id,
                            'account_id': fund.company_account_id.with_company(fund.company_id.id).account_id.id,
                            'debit': fund.amount,
                            'credit': 0,
                            'company_id': fund.company_id.id,
                        }
                        comp_vals = {
                            'ref': self.ref + '  - ' + fund.description,
                            'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
                            'date': self.date,
                            'company_id': fund.company_id.id,
                            'line_ids': [(0, 0, ob_debit_comp_vals), (0, 0, ob_credit_comp_vals)]
                        }
                        ob_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(comp_vals)
                        self.inter_move_ids |= ob_company_move
                        ob_company_move.action_post()
                        ob_company_move.message_post(
                            subject="Inter-Company Transaction - %s" % self.name,
                            body="Move created for %s from %s " % (fund.company_account_id.name, fund.company_id.name))

                order.state = 'post'

        return True

    # def button_post(self):
    #     move_obj = self.env['account.move'].sudo()
    #     voucher_amount = 0
    #     for order in self:
    #         if order.payment_type == 'pdc' and order.pdc_cleared == False:
    #             raise ValidationError('Sorry..PDC should be cleared to post the voucher')
    #         else:
    #             company = self.env['res.company'].browse(self._context.get('company_id')) or self.env.company
    #             lines = []
    #             amt = 0
    #             for data in order.line_id:
    #                 if order.is_petty_cash and not data.bp_description:
    #                     raise UserError("Enter a Valid Petty cash line Description")
    #                 if order.is_petty_cash and not data.supplier_invoice:
    #                     raise UserError("Select a Valid supplier Invoice")
    #                 if order.is_petty_cash and not data.invoice_date:
    #                     raise UserError("Choose a Valid Invoice Date")
    #                 if order.recipt_payment == 'payment':
    #                     vals = {
    #                         'account_id': data.account_id.id,
    #                         'partner_id': data.partner_id.id or False,
    #                         'name': data.label if data.label else data.supplier_invoice + '/' + str(
    #                             data.invoice_date.strftime('%d-%m-%Y')) + '/' + data.bp_description,
    #                         'debit': data.amount,
    #                         'tax_ids': [(6, 0, data.tax_ids.ids)],
    #                         'credit': 0,
    #                     }
    #                 if order.recipt_payment == 'receipt':
    #                     vals = {
    #                         'account_id': data.account_id.id,
    #                         'partner_id': data.partner_id.id or False,
    #                         'name': data.label if data.label else data.supplier_invoice + '/' + str(
    #                             data.invoice_date.strftime('%d-%m-%Y')) + '/' + data.bp_description,
    #                         'tax_ids': [(6, 0, data.tax_ids.ids)],
    #                         'credit': data.amount,
    #                         'debit': 0,
    #                     }
    #                 for i in data.tax_ids:
    #                     if i.type_tax_use == 'sale':
    #                         account = self.env['account.account'].search([('name', '=', 'Tax Received')], limit=1)
    #                         tax_amt = (data.amount * i.amount) / 100
    #                         tax_vals = {
    #                             'account_id': account.id,
    #                             'partner_id': data.partner_id.id,
    #                             'name': i.name,
    #                             'credit': tax_amt
    #                         }
    #                         lines.append((0, 0, tax_vals))
    #                     else:
    #                         account = self.env['account.account'].search([('name', '=', 'Tax Paid')], limit=1)
    #                         tax_amt = (data.amount * i.amount) / 100
    #                         tax_vals = {
    #                             'account_id': account.id,
    #                             'partner_id': data.partner_id.id,
    #                             'name': i.name,
    #                             'credit': tax_amt
    #                         }
    #                         lines.append((0, 0, tax_vals))
    #                     amt += i.amount
    #                 # if data.credit == 0 and data.debit == 0:
    #                 #     raise ValidationError('Please enter non zero values')
    #                 # else:
    #                 lines.append((0, 0, vals))
    #             if order.recipt_payment == 'payment':
    #                 l2 = {
    #                     'account_id': order.account_id.id,
    #                     'partner_id': order.partner_id.id or False,
    #                     'name': order.ref,
    #                     'debit': 0,
    #                     'credit': order.amount,
    #                 }
    #             if order.recipt_payment == 'receipt':
    #                 l2 = {
    #                     'account_id': order.account_id.id,
    #                     'partner_id': order.partner_id.id or False,
    #                     'name': order.ref,
    #                     'credit': 0,
    #                     'debit': order.amount + amt,
    #                     # 'tax_ids': [(6, 0, data.mapped('tax_tag_ids').ids)],
    #                 }
    #             if order.amount != 0:
    #                 lines.append((0, 0, l2))
    #             if order.move_id:
    #                 self.env['account.move.line'].search([('move_id', '=', order.move_id.id)]).unlink()
    #                 order.move_id.line_ids = lines
    #             else:
    #                 values = {
    #                     'move_type': 'entry',
    #                     'currency_id': order.currency_id.id,
    #                     'date': order.date,
    #                     'journal_id': order.journal_id.id,
    #                     'line_ids': lines,
    #                 }
    #                 result = self.env['account.move'].create(values)
    #                 result.action_post()
    #                 result.message_post(
    #                     body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
    #                 order.move_id = result.id
    #                 order.state = 'post'
    #
    #         if self.fund_transfer_ids:
    #             if self.payment_type == 'receipt':
    #                 ib_debit_vals = {
    #                     'name': self.ref,
    #                     'account_id': self.partner_id.property_account_receivable_id.id,
    #                     'journal_id': self.journal_id.id,
    #                     'partner_id': self.partner_id.id,
    #                     'date': self.date,
    #                     'debit': 0,
    #                     'credit': sum(order.line_id.mapped('amount')),
    #                 }
    #                 ib_credit_vals = {
    #                     'name': self.ref,
    #                     'account_id': self.journal_id.default_account_id.id,
    #                     'partner_id': self.partner_id.id,
    #                     'journal_id': self.journal_id.id,
    #                     'date': self.date,
    #                     'debit': sum(order.line_id.mapped('amount')),
    #                     'credit': 0,
    #                 }
    #                 vals = {
    #                     'name': '/',
    #                     'ref': self.name,
    #                     'journal_id': self.company_id.journal_id.id,
    #                     'date': self.date,
    #                     'line_ids': [(0, 0, ib_debit_vals), (0, 0, ib_credit_vals)]
    #                 }
    #                 inbound_move = self.env['account.move'].create(vals)
    #                 inbound_move.message_post(
    #                     body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
    #                 ib_val_lst = []
    #                 ib_credit_vals = {
    #                     'name': self.ref,
    #                     'account_id': self.partner_id.property_account_receivable_id.id,
    #                     'journal_id': self.journal_id.id,
    #                     'partner_id': self.partner_id.id,
    #                     'date': self.date,
    #                     'debit': sum(self.fund_transfer_ids.mapped('amount')),
    #                     'credit': 0,
    #                 }
    #                 ib_val_lst.append((0, 0, ib_credit_vals))
    #                 for fund in self.fund_transfer_ids:
    #                     ib_debit_vals = {
    #                         'name': fund.description,
    #                         'account_id': fund.related_account_id.id if fund.related_account_id.id else fund.company_id.related_account_id.id,
    #                         'journal_id': self.journal_id.id,
    #                         'partner_id': fund.company_id.partner_id.id,
    #                         'date': self.date,
    #                         'debit': 0,
    #                         'credit': fund.amount,
    #                     }
    #                     ib_val_lst.append((0, 0, ib_debit_vals))
    #                     # Entries in particular entity
    #                     ib_debit_comp_vals = {
    #                         'name': self.ref + " - " + fund.description,
    #                         'account_id': fund.company_id.with_company(fund.company_id.id).related_account_id.id,
    #                         'partner_id': self.company_id.partner_id.id,
    #                         'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
    #                         'date': self.date,
    #                         'debit': fund.amount,
    #                         'credit': 0,
    #                         'company_id': fund.company_id.id,
    #                     }
    #                     ib_credit_comp_vals = {
    #                         'name': self.ref + '  - ' + fund.description,
    #                         'partner_id': fund.partner_id.id,
    #                         'account_id': fund.company_account_id.with_company(fund.company_id.id).account_id.id,
    #                         'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
    #                         'date': self.date,
    #                         'debit': 0,
    #                         'credit': fund.amount,
    #                         'company_id': fund.company_id.id,
    #                     }
    #                     comp_vals = {
    #                         'name': self.ref + '  - ' + fund.description,
    #                         'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
    #                         'date': self.date,
    #                         'company_id': fund.company_id.id,
    #                         'line_ids': [(0, 0, ib_debit_comp_vals), (0, 0, ib_credit_comp_vals)]
    #                     }
    #                     ib_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(comp_vals)
    #                     ib_company_move.message_post(
    #                         body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
    #                 ib_entity_vals = {
    #                     'name': '/',
    #                     'ref': self.name,
    #                     'journal_id': self.company_id.journal_id.id,
    #                     'date': self.date,
    #                     'line_ids': ib_val_lst
    #                 }
    #                 inbound_entity_move = move_obj.create(ib_entity_vals)
    #                 inbound_entity_move.message_post(
    #                     body="Move created from an Inter company payment %s from %s" % (self.name, company.name))
    #             else:
    #                 ob_debit_vals_1 = {
    #                     'name': self.ref,
    #                     'account_id': self.company_id.related_account_id.id,
    #                     'partner_id': self.partner_id.id,
    #                     'debit': sum(order.fund_transfer_ids.mapped('amount')),
    #                     'credit': 0,
    #                 }
    #                 ob_credit_vals_2 = {
    #                     'name': self.ref,
    #                     'account_id': self.partner_id.property_account_payable_id.id,
    #                     'partner_id': self.partner_id.id,
    #                     'debit': 0,
    #                     'credit': sum(order.fund_transfer_ids.mapped('amount')),
    #                 }
    #                 vals = {
    #                     'name': '/',
    #                     'ref': self.name,
    #                     'journal_id': self.company_id.journal_id.id,
    #                     'date': self.date,
    #                     'line_ids': [(0, 0, ob_debit_vals_1), (0, 0, ob_credit_vals_2)]
    #                 }
    #                 outbound_move = move_obj.with_context(company_id=self.company_id.id).sudo().create(vals)
    #                 outbound_move.action_post()
    #                 outbound_move.message_post(
    #                     body="Move created from an Inter company payment %s from %s" % (
    #                     self.name, self.company_id.name))
    #
    #                 for fund in self.fund_transfer_ids:
    #                     ob_debit_comp_vals = {
    #                         'name': self.ref + " - " + fund.description,
    #                         'account_id': fund.company_id.with_company(fund.company_id.id).related_account_id.id,
    #                         'partner_id': self.company_id.partner_id.id,
    #                         'debit': 0,
    #                         'credit': fund.amount,
    #                         'company_id': fund.company_id.id,
    #                     }
    #                     ob_credit_comp_vals = {
    #                         'name': self.ref + '  - ' + fund.description,
    #                         'partner_id': fund.partner_id.id,
    #                         'account_id': fund.company_account_id.with_company(fund.company_id.id).account_id.id,
    #                         'debit': fund.amount,
    #                         'credit': 0,
    #                         'company_id': fund.company_id.id,
    #                     }
    #                     comp_vals = {
    #                         'name': self.ref + '  - ' + fund.description,
    #                         'journal_id': fund.company_id.with_company(fund.company_id.id).journal_id.id,
    #                         'date': self.date,
    #                         'company_id': fund.company_id.id,
    #                         'line_ids': [(0, 0, ob_debit_comp_vals), (0, 0, ob_credit_comp_vals)]
    #                     }
    #                     ob_company_move = move_obj.with_context(company_id=fund.company_id.id).sudo().create(comp_vals)
    #                     ob_company_move.action_post()
    #                     ob_company_move.message_post(body="Move created from an Inter company payment %s from %s" % (
    #                         self.name, self.company_id.name))
    #             order.state = 'post'
    #     return True

    def cancel(self):
        for order in self:
            order.state = 'cancel'
            if order and order.cheque_leaf_no:
                return {
                    'name': 'Cheque Cancel',
                    'type': 'ir.actions.act_window',
                    'res_model': 'cheque.nullify.purpose',
                    'view_mode': 'form',
                    'view_id': self.env.ref('kg_cheque_print.view_form_cheque_nullify').id,
                    'target': 'new',
                    'context': {
                        'default_message': 'Do You Want To Cancel This Cheque ?',
                        'active_id': order.id,
                        'active_model': order._name,
                        'default_voucher_id': order.id
                    },
                }
            if order.move_id:
                order.move_id.button_cancel()
        for item in self.sudo().inter_move_ids:
            item.sudo().button_draft()
            item.sudo().button_cancel()

        return

    def reset(self):
        for order in self:
            order.state = 'draft'
            if order.move_id:
                order.move_id.button_draft()
        for item in self.sudo().inter_move_ids:
            item.sudo().button_draft()
        return

    def print_cheque(self):
        self.ensure_one()
        return self.env.ref('kg_intercompany_fund_transfer.kg_journal_voucher_cheque_print_report').report_action(self)

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id.display_name:
            self.cheque_payee_name = self.partner_id.name


class JournalVoucherLine(models.Model):
    _name = 'journal.voucher.line'
    _inherit = ['mail.thread', 'analytic.mixin']
    _description = "Journal Voucher Line"

    voucher_id = fields.Many2one('journal.voucher', 'Voucher')
    partner_id = fields.Many2one('res.partner', 'Partner')
    account_id = fields.Many2one('account.account', 'Account')
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', 'Currency', related='company_id.currency_id', tracking=True)
    label = fields.Char('Narration')
    amount = fields.Monetary('Amount')
    debit = fields.Float('Debit')
    credit = fields.Float('Credit')
    tax_line_compute = fields.Boolean()
    tag_ids = fields.Many2many(comodel_name='account.account.tag', string="Tax Grids",
                               help="Tax tags populating this line")
    tax_ids = fields.Many2many('account.tax', 'voucher_line_rel', string="Taxes")
    tax_id = fields.Many2one('account.tax', "Tax Val")
    supplier_invoice = fields.Char()
    invoice_date = fields.Date()
    bp_description = fields.Char("Description")
    tax_amount = fields.Monetary("Tax Amount", compute="compute_tax_amount")
    sub_total = fields.Monetary("Subtotal", compute="compute_tax_amount")

    @api.onchange('tax_ids')
    def compute_tax_amount(self):
        for rec in self:
            tax_amt = 0
            for tax in rec.tax_ids:
                tax_amt += rec.amount * tax.amount / 100
            rec.tax_amount = tax_amt
            rec.sub_total = rec.amount + tax_amt

    @api.onchange('tax_ids')
    def _compute_tax_line(self):
        for rec in self:
            rec.tax_line_compute = 0
            for tax in rec.tax_ids:
                if tax.invoice_repartition_line_ids.tag_ids.ids:
                    for tag in tax.invoice_repartition_line_ids:
                        if tag.repartition_type == 'base':
                            for l in tag.tag_ids:
                                rec.tag_ids = [(4, l.id)]
                if tax.type_tax_use == 'sale':
                    for tag in tax.invoice_repartition_line_ids:
                        if tag.repartition_type == 'tax':
                            account_id = tag.account_id.id
                            grid = tag.tag_ids.ids
                            vals = {
                                'account_id': account_id,
                            }
                            copy = rec.copy(vals)
