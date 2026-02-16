from odoo import api, fields, models, _
from odoo.exceptions import UserError


class YggPaymentTable(models.Model):
    _name = 'ygg.payment.table'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Payment Table'
    _rec_name = 'corporate_id'
    _order = 'id DESC'

    corporate_id = fields.Many2one('res.partner', help="Get the client names", string="Corporate", domain="[('customer_rank', '>', 0)]")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    date_added = fields.Datetime("Added On")
    date_modified = fields.Datetime("Modified On")
    amount = fields.Float("Amount")
    amount_in_currency = fields.Monetary("Amount in Payment Currency", currency_field='currency_id')
    db_name = fields.Char("Database name")
    payment_reference = fields.Char("Payment Reference")
    reference_id = fields.Char("Reference")
    currency_id = fields.Many2one('res.currency', string="Payment Currency", help="Payment Currency")
    payment_id = fields.Many2one('account.payment', string='Payment', copy=False)
    move_ids = fields.Many2many('account.move', string='Journal Entry', copy=False)
    status = fields.Selection([('created', 'Created'), ('paid', 'Paid'), ('done', 'Done'), ('canceled', 'Canceled')], default='created', copy=False)
    inv_on_topup = fields.Boolean("Invoice on Topup", related="corporate_id.inv_on_topup", store=True)
    customer_type = fields.Selection("Customer Type", related="corporate_id.customer_type", store=True)
    corporate_region_id = fields.Many2one(related="corporate_id.corporate_region_id")
    company_id = fields.Many2one(related="corporate_region_id.company_id", store=True)
    payment_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Payment Journal', domain="[('type', '=', 'bank')]",
        required=False, copy=False)
    # entry_status = fields.Selection([('unaccounted', 'Unaccounted'),
    #                                  ('draft', 'Draft'),
    #                                  ('partial', 'Partially Accounted'),
    #                                  ('accounted', 'Accounted'),
    #                                  ('payment_generated', 'Payment Generated')],
    #                                 string='Entry Status', default='unaccounted')

    entry_status = fields.Selection([('unaccounted', 'Unaccounted'),
                                     ('invoice_created', 'Invoice Created'),
                                     ('invoice_posted', 'Invoice Posted'),
                                     ('payment_created', 'Payment Created'),
                                     ('payment_posted', 'Payment Posted')],
                                    string='Entry Status', default='unaccounted')

    check_entry_status = fields.Boolean(compute="compute_entry_status")

    # @api.onchange('move_ids', 'payment_id')
    # @api.depends('move_ids', 'payment_id')
    # def compute_entry_status(self):
    #     for rec in self:
    #         rec.check_entry_status = True
    #         if rec.payment_id:
    #             rec.write({'entry_status': 'payment_generated'})
    #         elif not rec.move_ids or all(m.state == 'cancel' for m in rec.move_ids):
    #             rec.write({'entry_status': 'unaccounted'})
    #         elif all(m.state in ['draft', 'cancel'] for m in rec.move_ids):
    #             rec.write({'entry_status': 'draft'})
    #         elif all(m.state in ['posted', 'cancel'] for m in rec.move_ids):
    #             rec.write({'entry_status': 'accounted'})
    #         else:
    #             rec.write({'entry_status': 'partial'})

    @api.onchange('move_ids', 'payment_id')
    @api.depends('move_ids', 'payment_id')
    def compute_entry_status(self):
        for rec in self:
            rec.check_entry_status = True
            if rec.payment_id and rec.payment_id.state == 'posted':
                rec.write({'entry_status': 'payment_posted'})
            elif rec.payment_id and rec.payment_id.state == 'draft':
                rec.write({'entry_status': 'payment_created'})
            elif rec.move_ids and rec.inv_on_topup and all(m.state == 'posted' and m.has_reconciled_entries for m in rec.move_ids):
                rec.write({'entry_status': 'payment_posted'})
            elif not rec.move_ids or all(m.state == 'cancel' for m in rec.move_ids):
                rec.write({'entry_status': 'unaccounted'})
            elif all(m.state in ['draft', 'cancel'] for m in rec.move_ids):
                rec.write({'entry_status': 'invoice_created'})
            elif all(m.state in ['posted', 'cancel'] for m in rec.move_ids):
                rec.write({'entry_status': 'invoice_posted'})
            else:
                rec.write({'entry_status': 'unaccounted'})

    def action_done(self):
        self.status = 'done'

    def action_draft(self):
        self.state = 'created'

    def action_reset(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.payment_id.action_draft()
        self.write({
            'status': 'created',
            'payment_id': False,
            'move_ids': False,
        })

    def action_cancel(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.payment_id.action_draft()
        self.payment_id.action_cancel()
        self.state = 'canceled'

    def view_payment(self):
        self.ensure_one()
        if self.payment_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Payment',
                'view_mode': 'form',
                'res_id': self.payment_id.id,
                'res_model': 'account.payment',
                'context': "{'create': False}"
            }

    def view_invoice(self):
        self.ensure_one()
        if self.move_ids:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Invoice',
                'view_mode': 'tree,form',
                'domain': [('id', 'in', self.move_ids.ids)],
                'res_model': 'account.move',
                'context': "{'create': False}"
            }

    def create_invoice(self):
        if self.move_ids and any(x.state != 'cancel' for x in self.move_ids):
            raise UserError(_("Already created an invoice!"))
        if not self.customer_type:
            raise UserError(
                _("Missing customer type!"))
        if self.inv_on_topup and self.customer_type != 'post_paid':
            self.create_inv_on_topup()
        else:
            if self.customer_type == 'post_paid':
                raise UserError(
                    _("Payment cannot be generated for a post paid customer!"))
            journal = self.env.company.legacy_sales_journal_id
            vals = []
            amount_base = self.amount_in_currency
            amount_com = self.amount_in_currency
            if self.env.company.currency_id.id != self.currency_id.id:
                amount_com = self.currency_id._convert(
                    amount_base, self.env.company.currency_id, self.env.company, self.date_added.date())
            if not self.corporate_id.get_currency_account('receivable'):
                raise UserError("No receivable account in corporate base currency!")
            vals.append((0, 0, {
                'name': 'Trade Receivable',
                'account_id': self.corporate_id.get_currency_account('receivable'),
                'partner_id': self.corporate_id.id,
                'debit': amount_com,
                'credit': 0.00,
                'currency_id': self.currency_id.id,
                'amount_currency': amount_base,
            }))
            vals.append((0, 0, {
                'name': 'Deferred AR',
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('deferred'),
                'debit': 0.00,
                'credit': amount_com,
                'currency_id': self.currency_id.id,
                'amount_currency': -amount_base,
            }))

            if self.customer_type == 'special':
                vals.append((0, 0, {
                    'name': 'Deferred AR',
                    'partner_id': self.corporate_id.id,
                    'account_id': self.corporate_id.get_currency_account('deferred'),
                    'debit': amount_com,
                    'credit': 0.00,
                    'currency_id': self.currency_id.id,
                    'amount_currency': amount_base,
                }))
                vals.append((0, 0, {
                    'name': "Advance Amount",
                    'partner_id': self.corporate_id.id,
                    'account_id': self.corporate_id.get_currency_account('advance'),
                    'debit': 0.00,
                    'credit': amount_com,
                    'currency_id': self.currency_id.id,
                    'amount_currency': -amount_base,
                }))

            move = self.env['account.move'].create({
                'ref': 'Issue of pro forma invoice',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'journal_id': journal.id,
                'ygg_payment_id': self.id,
                'inv_total': amount_base,
                'date': fields.Date.today(),
                'line_ids': vals,
            })

            self.move_ids |= move
            if self.customer_type != 'special':
                move.action_post() #manual posting
                move_id = move._reverse_moves(cancel=True)
                move_id.write({'ref': 'Reversal of ' + move.name})
                self.move_ids |= move_id
        self.write({
            'status': 'done',
        })

    def create_payment(self):
        if self.payment_id and self.payment_id.state != 'cancel':
            raise UserError(_("Already created a payment!"))
        if not self.customer_type:
            raise UserError(
                _("Missing customer type!"))
        if self.customer_type == 'post_paid':
            raise UserError(
                _("Payment cannot be generated for a post paid customer!"))
        if self.inv_on_topup and not self.move_ids:
            raise UserError(
                _("You cannot create payment without invoice!"))
        if self.inv_on_topup:
            raise UserError(
                _("Unable to generate payment for invoice on topup enabled topups!"))

        if self.payment_journal_id:
            journal = self.payment_journal_id
        else:
            journal = self.env.company.payment_journal_id
        amount_base = self.amount_in_currency
        if self.inv_on_topup:
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount_base,
                'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_ygg_payment': True,
                'ygg_payment_id': self.id,
                'has_invoice': True,
                'customer_type': self.customer_type,
                'journal_id': journal.id,
                'partner_id': self.corporate_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
        else:
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount_base,
                'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_ygg_payment': True,
                'ygg_payment_id': self.id,
                'has_invoice': False,
                'customer_type': self.customer_type,
                'journal_id': journal.id,
                'partner_id': self.corporate_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
            # payment_id.action_post() #manual posting
        self.write({
            'status': 'paid',
        })

    def action_post_entries(self):
        active_ids = self.env.context.get('active_ids')
        payments = self.env['ygg.payment.table'].browse(active_ids)
        for rec in payments:
            if rec.move_ids and rec.entry_status == 'invoice_created':
                rec.move_ids.action_post()
            elif rec.payment_id and rec.entry_status == 'payment_created':
                rec.payment_id.action_post()
            rec.compute_entry_status()

    def create_single_invoice(self):
        active_ids = self.env.context.get('active_ids')
        payments = self.env['ygg.payment.table'].browse(active_ids)
        for rec in payments:
            rec.create_invoice()
            rec.compute_entry_status()

    def create_single_payment(self):
        active_ids = self.env.context.get('active_ids')
        payments = self.env['ygg.payment.table'].browse(active_ids)
        for rec in payments:
            rec.create_payment()
            rec.compute_entry_status()

    def create_inv_on_topup(self):
        if 'cancel' in self.move_ids.mapped('state'):
            raise UserError(
                _("Already generated an invoice against this payment.\nYou can manually cancel the created invoice before creating another one."))
        journal = self.env.company.legacy_sales_journal_id
        vals = []
        amount_base = self.amount_in_currency
        amount_com = self.amount_in_currency
        if self.env.company.currency_id.id != self.currency_id.id:
            amount_com = self.currency_id._convert(
                amount_base, self.env.company.currency_id, self.env.company, self.date_added.date())
        if not self.corporate_id.get_currency_account('receivable'):
            raise UserError("No receivable account in corporate base currency!")

        
        vals.append((0, 0, {
            'name': 'Trade Receivable',
            'partner_id': self.corporate_id.id,
            'account_id': self.corporate_id.get_currency_account('receivable'),
            'debit': amount_com,
            'credit': 0.00,
            'currency_id': self.currency_id.id,
            'amount_currency': amount_base,
        }))
        vals.append((0, 0, {
            'name': 'Deferred AR',
            'partner_id': self.corporate_id.id,
            'account_id': self.corporate_id.get_currency_account('deferred'),
            'debit': 0.00,
            'credit': amount_com,
            'currency_id': self.currency_id.id,
            'amount_currency': -amount_base,
        }))

        if self.corporate_id.customer_type == 'special':            
            vals.append((0, 0, {
                'name': 'Deferred AR',
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('deferred'),
                'debit': amount_com,
                'credit': 0.00,
                'currency_id': self.currency_id.id,
                'amount_currency': amount_base,
            }))
            vals.append((0, 0, {
                'name': "Advance Amount",
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('advance'),
                'debit': 0.00,
                'credit': amount_com,
                'currency_id': self.currency_id.id,
                'amount_currency': -amount_base,
            }))

        move = self.env['account.move'].create({
            'ref': 'Issue of pro forma invoice',
            'move_type': 'entry',
            'is_ygg_entry': True,
            'journal_id': journal.id,
            'partner_id': self.corporate_id.id,
            'ygg_payment_id': self.id,
            'inv_total': amount_base,
            'date': fields.Date.today(),
            'line_ids': vals,
        })

        self.move_ids |= move
        # move.action_post() #manual posting

    # @api.model
    # def create(self, vals):
    #     res = super(YggPaymentTable, self).create(vals)
    #     if res.inv_on_topup and self.customer_type != 'post_paid':
    #         res.create_inv_on_topup()
    #     return res