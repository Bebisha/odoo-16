from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date


class YggMerchantTopup(models.Model):
    _name = 'ygg.merchant.topup'
    _rec_name = 'merchant_id'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Merchant Topup'
    _order = 'id desc'

    amount = fields.Monetary('Advance Amount')
    currency_id = fields.Many2one('res.currency', string='Topup Currency', required=True, default=lambda self: self.env.company.currency_id)
    status = fields.Selection([('created', 'Created'), ('paid', 'Paid'), ('done', 'Done'), ('canceled', 'Canceled')], default='created', copy=False)
    merchant_id = fields.Many2one('res.partner', string="Merchant",
                                   domain="[('api_preset', '=', 'api'),('supplier_rank', '>', 0)]")
    top_up_date = fields.Datetime('TopUp Date', required=True, default=fields.Date.today)
    move_ids = fields.Many2many('account.move', string='Journal Entry', copy=False)
    payment_id = fields.Many2one('account.payment', string='Payment', copy=False)
    merchant_type = fields.Selection(string="Merchant Type", related="merchant_id.customer_type", store=True)
    base_currency_id = fields.Many2one(string="Merchant Base Currency", related="merchant_id.base_currency_id", store=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)

    topup_status = fields.Selection([('unaccounted', 'Unaccounted'),
                                     ('invoice_created', 'Bill Created'),
                                     ('invoice_posted', 'Bill Posted'),
                                     ('payment_created', 'Payment Created'),
                                     ('payment_posted', 'Payment Posted')],
                                    string='Entry Status', default='unaccounted')
    payment_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Payment Journal',
        required=False, copy=False, domain="[('type', '=', 'bank')]")

    check_topup_status = fields.Boolean(compute="compute_topup_status")

    @api.onchange('merchant_id')
    def onchange_merchant_id(self):
        self.currency_id = self.merchant_id.base_currency_id.id

    @api.onchange('move_ids', 'payment_id')
    @api.depends('move_ids', 'payment_id')
    def compute_topup_status(self):
        for rec in self:
            rec.check_topup_status = True
            if rec.payment_id and rec.payment_id.state == 'posted':
                rec.write({'topup_status': 'payment_posted'})
            elif rec.payment_id and rec.payment_id.state == 'draft':
                rec.write({'topup_status': 'payment_created'})
            elif rec.move_ids and all(m.state == 'posted' and m.has_reconciled_entries for m in rec.move_ids):
                rec.write({'topup_status': 'payment_posted'})
            elif not rec.move_ids or all(m.state == 'cancel' for m in rec.move_ids):
                rec.write({'topup_status': 'unaccounted'})
            elif all(m.state in ['draft', 'cancel'] for m in rec.move_ids):
                rec.write({'topup_status': 'invoice_created'})
            elif all(m.state in ['posted', 'cancel'] for m in rec.move_ids):
                rec.write({'topup_status': 'invoice_posted'})
            else:
                rec.write({'topup_status': 'unaccounted'})

    def action_reset(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.payment_id.action_draft()
        self.write({
            'status': 'created',
            'move_ids': False,
        })
        self.compute_topup_status()

    def action_cancel(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.payment_id.action_draft()
        self.payment_id.action_cancel()
        self.state = 'canceled'
        self.compute_topup_status()

    def action_draft(self):
        self.state = 'created'
        self.compute_topup_status()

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

    def view_bill(self):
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

    def create_bill(self):
        if self.move_ids and any(x.state != 'cancel' for x in self.move_ids):
            raise UserError(_("Already created an invoice!"))
        if not self.merchant_id.customer_type:
            raise UserError(
                _("Missing customer type!"))

        if not self.merchant_id.api_preset:
            raise UserError(
                _("Missing customer type (API/PRESET)!"))

        if self.merchant_id.customer_type != 'pre_paid':
            raise UserError(
                _("Only prepaid merchant can create the bill!"))

        if self.merchant_id.api_preset != 'api':
            raise UserError(
                _("Merchant should be prepaid API merchant!"))

        if not self.merchant_id.corporate_region_id:
            raise UserError(
                _("Missing region in merchant!"))

        if self.payment_journal_id:
            journal = self.payment_journal_id
        else:
            journal = self.env.company.topup_journal_id
        vals = []
        amount = self.amount
        if self.env.company.currency_id.id != self.currency_id.id:
            amount = self.currency_id._convert(
                self.amount, self.env.company.currency_id, self.env.company, date.today())
            c_amount = self.env.company.currency_id._convert(
                amount, self.currency_id, self.env.company, date.today())
        if not self.merchant_id.get_currency_account('payable'):
            raise UserError("No payable account in merchant base currency!")
        if not self.merchant_id.adv_account_id:
            raise UserError("Missing Merchant Advance account!")
        vals.append((0, 0, {
            'name': 'Advance to suppliers',
            'account_id': self.merchant_id.adv_account_id.id,
            'partner_id': self.merchant_id.id,
            'debit': amount,
            'credit': 0.00,
            'currency_id': self.currency_id.id,
            'amount_currency': self.amount,
        }))
        vals.append((0, 0, {
            'name': 'Accounts Payable',
            'partner_id': self.merchant_id.id,
            'account_id': self.merchant_id.get_currency_account('payable'),
            'debit': 0.00,
            'credit': amount,
            'currency_id': self.currency_id.id,
            'amount_currency': -self.amount,
        }))

        move = self.env['account.move'].create({
            'ref': 'Advance request to merchant/retailer for top up',
            'move_type': 'entry',
            'is_ygg_entry': True,
            'journal_id': journal.id,
            'ygg_merchant_topup_id': self.id,
            'date': fields.Date.today(),
            'line_ids': vals,
        })

        self.move_ids |= move
        self.write({
            'status': 'done',
        })
        self.compute_topup_status()

    def action_post_entries(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.merchant.topup'].browse(active_ids)
        for rec in topups:
            if rec.move_ids and rec.entry_status == 'invoice_created':
                rec.move_ids.action_post()
            elif rec.payment_id and rec.entry_status == 'payment_created':
                rec.payment_id.action_post()
            rec.compute_entry_status()

    def create_single_invoice(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.merchant.topup'].browse(active_ids)
        for rec in topups:
            rec.create_invoice()
            rec.compute_topup_status()

    def create_single_payment(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.merchant.topup'].browse(active_ids)
        for rec in topups:
            rec.create_payment()
            rec.compute_topup_status()

    def create_payment(self):
        if self.payment_id and self.payment_id.state != 'cancel':
            raise UserError(_("Already created a payment!"))
        if not self.merchant_id.customer_type:
            raise UserError(
                _("Missing customer type!"))

        if self.merchant_id.customer_type == 'post_paid':
            raise UserError(
                _("Topup cannot be generated for a post paid customer!"))
        if self.payment_journal_id:
            journal = self.payment_journal_id
        else:
            journal = self.env.company.topup_journal_id
        amount = self.amount
        if self.env.company.currency_id.id != self.currency_id.id:
            amount = self.currency_id._convert(
                self.amount, self.env.company.currency_id, self.env.company, date.today())
        if self.merchant_id.inv_on_topup:
            # self.create_inv_on_yopup()
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_topup': True,
                'ygg_topup_id': self.id,
                'has_invoice': True,
                'customer_type': self.merchant_id.customer_type,
                'journal_id': journal.id,
                'enable_charge': True,
                'partner_id': self.merchant_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
        else:
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_topup': True,
                'ygg_topup_id': self.id,
                'has_invoice': False,
                'customer_type': self.merchant_id.customer_type,
                'journal_id': journal.id,
                'enable_charge': True,
                'partner_id': self.merchant_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
            # payment_id.action_post() #manual posting
        self.write({
            'status': 'paid',
        })
        self.compute_topup_status()

    def action_done(self):
        self.status = 'done'
        self.compute_topup_status()