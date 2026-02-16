from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date


class YggTopup(models.Model):
    _name = 'ygg.topup'
    _rec_name = 'reference_id'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Topup'
    _order = 'id desc'

    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    db_name = fields.Char("Database Name")
    amount = fields.Monetary('Amount')
    amount_payable = fields.Monetary('Amount Payable')
    service_fee = fields.Monetary('Service Fee')
    service_fee_vat = fields.Monetary('Vat Amount')
    currency_id = fields.Many2one('res.currency', string='Topup Currency')
    status = fields.Selection([('created', 'Created'), ('paid', 'Paid'), ('done', 'Done'), ('canceled', 'Canceled')], default='created', copy=False)
    corporate_id = fields.Many2one('res.partner', string="Corporate",
                                   domain="[('customer_rank', '>', 0), ('customer_type', '=', 'pre_paid')]")
    corporate_region_id = fields.Many2one(related="corporate_id.corporate_region_id")
    company_id = fields.Many2one(related="corporate_region_id.company_id", store=True)
    balance_amount = fields.Monetary('Balance Amount')
    invoice_number = fields.Integer('Invoice Number')
    current_balance = fields.Monetary('Current Balance')
    top_up_date = fields.Datetime('TopUp Date')
    order_id = fields.Integer('Order ID')
    reference_id = fields.Char('Reference ID')
    move_ids = fields.Many2many('account.move', string='Journal Entry', copy=False)
    payment_id = fields.Many2one('account.payment', string='Payment', copy=False)
    mode_of_payment = fields.Selection(
        [('online', 'Card'), ('wire', 'Wire')],
        default='online',
        string="Payment Method"
    )
    proforma_invoice = fields.Selection([('link_proforma', 'Link Existing Pro-Forma Invoice'),
                                     ('create_proforma', 'Create Pro-Forma Invoice')], string="Pro-Forma")
    selected = fields.Boolean(related="proforma_id.selected")
    proforma_id = fields.Many2one('ygg.proforma.invoice', string='Pro-Forma Invoice', copy=False,
                                  help="Invoices with the same corporate and the same reference",
                                  domain="[('partner_id', '=', corporate_id), ('state', '=', 'done')]")
    inv_on_topup = fields.Boolean("Invoice on Topup", related="corporate_id.inv_on_topup", store=True)
    customer_type = fields.Selection("Customer Type", related="corporate_id.customer_type", store=True)
    base_currency_id = fields.Many2one(string="Corporate Base Currency", related="corporate_id.base_currency_id", store=True)
    payment_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Payment Journal', domain="[('type', '=', 'bank')]",
        required=False, copy=False)

    topup_status = fields.Selection([('unaccounted', 'Unaccounted'),
                                     ('invoice_created', 'Invoice Created'),
                                     ('invoice_posted', 'Invoice Posted'),
                                     ('payment_created', 'Payment Created'),
                                     ('payment_posted', 'Payment Posted')],
                                    string='Entry Status', default='unaccounted')

    check_topup_status = fields.Boolean(compute="compute_topup_status")

    @api.onchange('move_ids', 'payment_id')
    @api.depends('move_ids', 'payment_id')
    def compute_topup_status(self):
        for rec in self:
            rec.check_topup_status = True
            if rec.payment_id and rec.payment_id.state == 'posted':
                rec.write({'topup_status': 'payment_posted'})
            elif rec.payment_id and rec.payment_id.state == 'draft':
                rec.write({'topup_status': 'payment_created'})
            elif rec.move_ids and rec.inv_on_topup and all(m.state == 'posted' and m.has_reconciled_entries for m in rec.move_ids):
                rec.write({'topup_status': 'payment_posted'})
            elif not rec.move_ids or all(m.state == 'cancel' for m in rec.move_ids):
                rec.write({'topup_status': 'unaccounted'})
            elif all(m.state in ['draft', 'cancel'] for m in rec.move_ids):
                rec.write({'topup_status': 'invoice_created'})
            elif all(m.state in ['posted', 'cancel'] for m in rec.move_ids):
                rec.write({'topup_status': 'invoice_posted'})
            else:
                rec.write({'topup_status': 'unaccounted'})

    @api.onchange('proforma_id')
    def onchange_proforma_id(self):
        topup = self.env['ygg.topup'].search([('proforma_id', '=', self.proforma_id.id), ('id', '!=', self._origin.id)])
        if self.proforma_id and topup:
            raise UserError(_("Pro-forma invoice (%s) is already selected in another topup!" % self.proforma_id.name))

    def action_reset(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.payment_id.action_draft()
        self.write({
            'status': 'created',
            'move_ids': False,
            'payment_id': False,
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

    def action_create_proforma(self):
        amount = self.amount
        if self.currency_id != self.corporate_id.base_currency_id:
            amount = self.currency_id._convert(
                        self.amount, self.corporate_id.base_currency_id, self.env.company, date.today())
        val = [(0, 0, {
            'product_id': self.env.company.topup_product_id.id,
            'name': self.env.company.topup_product_id.name,
            'qty': 1,
            'price_unit': amount,
            'currency_id': self.currency_id.id,
        })]
        proforma = self.env['ygg.proforma.invoice'].create({
                'partner_id': self.corporate_id.id,
                'currency_id': self.currency_id.id,
                'date': self.top_up_date,
                'reference': self.reference_id,
                'proforma_line_ids': val
              })
        proforma.action_done()
        self.proforma_id = proforma.id

    def view_proforma_inv(self):
        self.ensure_one()
        if self.proforma_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Pro-Forma Invoice',
                'view_mode': 'form',
                'res_id': self.proforma_id.id,
                'res_model': 'ygg.proforma.invoice',
                'context': "{'create': False}"
            }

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

    def create_inv_on_topup(self):
        if 'cancel' in self.move_ids.mapped('state'):
            raise UserError(
                _("Already generated an invoice against this topup.\nYou can manually cancel the created invoice before creating another one."))
        journal = self.env.company.topup_journal_id
        vals = []
        sign = 1
        product = self.env.company.topup_product_id
        amount = self.amount + self.service_fee + self.service_fee_vat
        loc_amount = self.amount + self.service_fee + self.service_fee_vat
        service_fee =self.service_fee
        service_fee_vat =self.service_fee_vat
        loc_service_fee =self.service_fee
        loc_service_fee_vat =self.service_fee_vat
        if self.env.company.currency_id.id != self.currency_id.id:
            amount = self.currency_id._convert(
                amount, self.env.company.currency_id, self.env.company, date.today())
            service_fee = self.currency_id._convert(
                self.service_fee, self.env.company.currency_id, self.env.company, date.today())
            service_fee_vat = self.currency_id._convert(
                self.service_fee_vat, self.env.company.currency_id, self.env.company, date.today())
        if self.env.company.currency_id.id != self.corporate_id.base_currency_id.id:
            loc_amount = self.env.company.currency_id._convert(
                amount, self.corporate_id.base_currency_id, self.env.company, date.today())
            loc_service_fee = self.env.company.currency_id._convert(
                service_fee, self.corporate_id.base_currency_id, self.env.company, date.today())
            loc_service_fee_vat = self.env.company.currency_id._convert(
                service_fee_vat, self.corporate_id.base_currency_id, self.env.company, date.today())

        if not self.corporate_id.get_currency_account('receivable'):
            raise UserError("No receivable account in corporate base currency!")

        vals.append((0, 0, {
            'name': product.name,
            'partner_id': self.corporate_id.id,
            'account_id': self.corporate_id.get_currency_account('deferred'),
            'debit': 0.00,
            'credit': amount - (service_fee + service_fee_vat),
            'currency_id': self.corporate_id.base_currency_id.id,
            'amount_currency': -(loc_amount - (loc_service_fee + loc_service_fee_vat)),
        }))

        if service_fee_vat:
            vals.append((0, 0, {
                'name': "Service Fee Vat",
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('vat_output'),
                'debit': 0.00,
                'credit': service_fee_vat,
                'currency_id': self.corporate_id.base_currency_id.id,
                'amount_currency': -loc_service_fee_vat,
            }))
        if service_fee:
            if not self.payment_journal_id.bank_charge_account:
                raise UserError(_("Please configure the Service Charge Account in the Payment Journal."))
            vals.append((0, 0, {
                'name': "Service Fee",
                'partner_id': self.corporate_id.id,
                'account_id': self.payment_journal_id.bank_charge_account.id,
                'debit': 0.00,
                'credit': service_fee,
                'currency_id': self.corporate_id.base_currency_id.id,
                'amount_currency': -loc_service_fee,
            }))
        vals.append((0, 0, {
            'name': product.name,
            'partner_id': self.corporate_id.id,
            'account_id': self.corporate_id.get_currency_account('receivable'),
            'debit': amount,
            'credit': 0.00,
            'currency_id': self.corporate_id.base_currency_id.id,
            'amount_currency': loc_amount,
        }))


        if self.corporate_id.customer_type == 'special':
            vals.append((0, 0, {
                'name': product.name,
                'partner_id': self.corporate_id.id,
                'account_id': product.property_account_income_id.id if product.property_account_income_id else product.categ_id.property_account_income_categ_id.id,
                'debit': amount,
                'credit': 0.00,
                'currency_id': self.corporate_id.base_currency_id.id,
                'amount_currency': loc_amount,
            }))
            vals.append((0, 0, {
                'name': "Advance Amount",
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('advance'),
                'debit': 0.00,
                'credit': amount,
                'currency_id': self.corporate_id.base_currency_id.id,
                'amount_currency': -loc_amount,
            }))

        move = self.env['account.move'].create({
            'ref': 'Issue of pro forma invoice',
            'move_type': 'entry',
            'is_ygg_entry': True,
            'journal_id': journal.id,
            'partner_id': self.corporate_id.id,
            'ygg_topup_id': self.id,
            'inv_total': loc_amount,
            'date': fields.Date.today(),
            'line_ids': vals,
        })

        self.move_ids |= move
        self.compute_topup_status()
        # move.action_post() #manual posting

    def create_invoice(self):
        if not self.payment_journal_id:
            raise UserError(_("Please set the Payment Journal."))
        if self.move_ids and any(x.state != 'cancel' for x in self.move_ids):
            raise UserError(_("Already created an invoice!"))
        if self.corporate_id.inv_on_topup and self.corporate_id.customer_type != 'post_paid':
            self.create_inv_on_topup()
        else:
            if not self.corporate_id.customer_type:
                raise UserError(
                    _("Missing customer type!"))

            if self.corporate_id.customer_type == 'post_paid':
                raise UserError(
                    _("Topup cannot be generated for a post paid customer!"))
            journal = self.env.company.topup_journal_id
            vals = []
            product = self.env.company.topup_product_id
            amount = self.amount + self.service_fee + self.service_fee_vat if not self.inv_on_topup else self.amount

            if self.env.company.currency_id.id != self.currency_id.id:
                amount = self.currency_id._convert(
                    amount, self.env.company.currency_id, self.env.company, date.today())
            if not self.corporate_id.get_currency_account('receivable'):
                raise UserError("No receivable account in corporate base currency!")
            vals.append((0, 0, {
                'name': product.name,
                'account_id': self.corporate_id.get_currency_account('receivable'),
                'partner_id': self.corporate_id.id,
                'debit': amount,
                'credit': 0.00,
                'currency_id': self.currency_id.id,
                'amount_currency': self.amount + self.service_fee + self.service_fee_vat if not self.inv_on_topup else self.amount,
            }))
            vals.append((0, 0, {
                'name': product.name,
                'partner_id': self.corporate_id.id,
                'account_id': self.corporate_id.get_currency_account('deferred'),
                'debit': 0.00,
                'credit': amount,
                'currency_id': self.currency_id.id,
                'amount_currency': -(self.amount + self.service_fee + self.service_fee_vat) if not self.inv_on_topup else self.amount,
            }))

            if self.corporate_id.customer_type == 'special':
                vals.append((0, 0, {
                    'name': product.name,
                    'partner_id': self.corporate_id.id,
                    'account_id': product.property_account_income_id.id if product.property_account_income_id else product.categ_id.property_account_income_categ_id.id,
                    'debit': amount,
                    'credit': 0.00,
                    'currency_id': self.currency_id.id,
                    'amount_currency': self.amount,
                }))
                vals.append((0, 0, {
                    'name': "Advance Amount",
                    'partner_id': self.corporate_id.id,
                    'account_id': self.corporate_id.get_currency_account('advance'),
                    'debit': 0.00,
                    'credit': amount,
                    'currency_id': self.currency_id.id,
                    'amount_currency': -self.amount,
                }))

            move = self.env['account.move'].create({
                'ref': 'Issue of pro forma invoice',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'journal_id': journal.id,
                'ygg_topup_id': self.id,
                'inv_total': self.amount,
                'date': fields.Date.today(),
                'line_ids': vals,
            })

            self.move_ids |= move
            if self.corporate_id.customer_type != 'special':
                move.action_post() #manual posting
                move_id = move._reverse_moves(cancel=True)
                move_id.write({'ref': 'Reversal of ' + move.name})
                self.move_ids |= move_id
        self.write({
            'status': 'done',
        })
        self.compute_topup_status()

    def action_post_entries(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.topup'].browse(active_ids)
        for rec in topups:
            if rec.move_ids and rec.entry_status == 'invoice_created':
                rec.move_ids.action_post()
            elif rec.payment_id and rec.entry_status == 'payment_created':
                rec.payment_id.action_post()
            rec.compute_entry_status()

    def create_single_invoice(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.topup'].browse(active_ids)
        for rec in topups:
            rec.create_invoice()
            rec.compute_topup_status()

    def create_single_payment(self):
        active_ids = self.env.context.get('active_ids')
        topups = self.env['ygg.topup'].browse(active_ids)
        for rec in topups:
            rec.create_payment()
            rec.compute_topup_status()

    def create_payment(self):
        if self.payment_id and self.payment_id.state != 'cancel':
            raise UserError(_("Already created a payment!"))
        if self.inv_on_topup:
            raise UserError(_("No need to generate payment against one of the selected topup!"))
        if not self.corporate_id.customer_type:
            raise UserError(
                _("Missing customer type!"))

        if self.currency_id != self.base_currency_id:
            raise UserError(_("Topup currency should be same as corporate base currency!"))

        if self.corporate_id.customer_type == 'post_paid':
            raise UserError(
                _("Topup cannot be generated for a post paid customer!"))
        if self.payment_journal_id:
            journal = self.payment_journal_id
        else:
            journal = self.env.company.topup_journal_id
        amount = self.amount
        service_fee = self.service_fee
        vat_amount = self.service_fee_vat
        if self.env.company.currency_id.id != self.currency_id.id:
            amount = self.currency_id._convert(
                amount, self.env.company.currency_id, self.env.company, self.top_up_date.date or date.today())
            service_fee = self.currency_id._convert(
                service_fee, self.env.company.currency_id, self.env.company, self.top_up_date.date or date.today())
            vat_amount = self.currency_id._convert(
                vat_amount, self.env.company.currency_id, self.env.company, self.top_up_date.date or date.today())

        if self.corporate_id.inv_on_topup:
            # self.create_inv_on_yopup()
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount,
                'vz_bank_charge': service_fee,
                'service_fee_vat': vat_amount,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_topup': True,
                'ygg_topup_id': self.id,
                'has_invoice': True,
                'customer_type': self.corporate_id.customer_type,
                'journal_id': journal.id,
                'enable_charge': True,
                'partner_id': self.corporate_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
        else:
            payment_vals = {
                'date': fields.Date.today(),
                'amount': amount,
                'vz_bank_charge': service_fee,
                'service_fee_vat': vat_amount,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'is_topup': True,
                'ygg_topup_id': self.id,
                'has_invoice': False,
                'customer_type': self.corporate_id.customer_type,
                'journal_id': journal.id,
                'enable_charge': True,
                'partner_id': self.corporate_id.id,
                'payment_method_id': self.env.ref(
                    'account.account_payment_method_manual_in').id,
            }
            payment_id = self.env['account.payment'].create(payment_vals)
            self.payment_id = payment_id.id
        self.write({
            'status': 'paid',
        })
        self.compute_topup_status()

    def action_done(self):
        self.status = 'done'
        self.compute_topup_status()

    # @api.model
    # def create(self, vals):
    #     res = super(YggTopup, self).create(vals)
    #     if res.corporate_id.inv_on_topup and self.corporate_id.customer_type != 'post_paid':
    #         res.create_inv_on_topup()
    #     return res