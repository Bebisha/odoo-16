from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ContributionLine(models.Model):
    _name = 'gift.contribution.line'
    _order = 'id desc'

    ygg_record_id = fields.Integer("YGG Record Id", copy=False)
    db_name = fields.Char("YGG DB Name")
    brand_id = fields.Many2one(related='contribution_line_id.brand_id')
    name = fields.Char("Name")
    amount = fields.Monetary("Amount", digits='Product Price')
    message = fields.Text("Message")
    contributor_id = fields.Many2one('res.partner', string="Contributor")
    gift_id = fields.Integer("Gift Id")
    created_on = fields.Datetime("Date Added")
    state = fields.Selection(
        [("contributed", "Contributed"), ("created", "Created"), ("progress", "Progress"), ("cancelled", "Cancelled"), ("expired", "expired"),
         ("refund-initiated", "Refund Initiated"), ("entry_created", "Entry Created"), ("entry_posted", "Entry Posted"), ("inter_company", "Inter-company Entry")], default='contributed',
        string='Status', copy=False)
    amount_in_aed = fields.Float('Amount In AED')
    contribution_line_id = fields.Many2one('group.gift.orders', string="Group Gift Order")
    region_id = fields.Many2one('res.company', "Region ID", default=lambda self: self.env.user.company_id)
    process_fees = fields.Monetary('Service Fee', digits='Product Unit of Measure')
    vat_amount = fields.Monetary('VAT Amount', digits='Product Unit of Measure')
    commission_amount = fields.Float('Commission Amount', digits='Product Unit of Measure')
    currency_id = fields.Many2one('res.currency', string="Contributed Currency")
    company_id = fields.Many2one('res.company', string="Company", related="contribution_line_id.company_id", store=True)
    currency_name = fields.Char(related="currency_id.name", string="Currency Name")

    payment_gateway_id = fields.Many2one('payment.gateway', string='Payment Method')
    comm_calculated = fields.Boolean(default=False, copy=False)
    inv_id = fields.Char(string="Invoice ID", default=False)
    inter_company = fields.Boolean(default=False, copy=False)
    move_ids = fields.Many2many('account.move', string="Entry", copy=False)
    move_id = fields.Many2one('account.move', string="Payment Entry", copy=False)
    sale_entry_id = fields.Many2one('account.move', string="Contribution Entry", copy=False)
    select_order = fields.Boolean('Select', default=True)
    hide_create_button = fields.Boolean('Hide Button', compute="compute_hide_create_button")
    receivable_amount = fields.Float('Receivable Amount', related="payment_gateway_id.receivable_amount")
    settlement_party = fields.Many2one('res.partner', string='Settlement Party',
                                       related="payment_gateway_id.partner_id")
    settlement_currency_id = fields.Many2one('res.currency', string='Settlement Currency',
                                             related="payment_gateway_id.partner_id.currency_id")
    settlement_service_fee = fields.Monetary('Settlement Service Fee', currency_field='settlement_currency_id')
    settlement_vat_amount = fields.Monetary('Settlement VAT Amount', currency_field='settlement_currency_id')

    @api.depends('contribution_line_id', 'currency_name')
    def compute_hide_create_button(self):
        for rec in self:
            rec.hide_create_button = False
            if rec.inter_company:
                rec.hide_create_button = False
            elif not rec.contribution_line_id.is_intercompany:
                rec.hide_create_button = False
            else:
                if rec.currency_name == rec.contribution_line_id.currency_id.name:
                    rec.hide_create_button = False
                else:
                    rec.hide_create_button = True
            if rec.sudo().sale_entry_id.state == 'draft':
                rec.state = 'entry_created'
            elif rec.sudo().sale_entry_id.state == 'posted':
                rec.state = 'entry_posted'
            elif rec.inter_company:
                rec.state = 'inter_company'

    def action_post_entries(self):
        active_ids = self.env.context.get('active_ids')
        contributions = self.env['gift.contribution.line'].browse(active_ids).filtered(lambda x:x.state == 'entry_created')
        for rec in contributions:
            if rec.sudo().sale_entry_id.state == 'draft':
                rec.sudo().sale_entry_id.action_post()
                rec.state = 'entry_posted'

    def action_view_journal_entry(self):
        tree_id = self.env.ref('kg_ygg_database.view_ygg_invoice_tree').id
        form_id = self.env.ref('account.view_move_form').id
        move_ids = self.sudo().sale_entry_id.sudo().ids
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', move_ids)],
            'context': "{'create': False}",
            'views': [(tree_id, 'tree'), (form_id, 'form')],
        }

    def create_sale_entry(self):
        receivable_journal = self.env.company.receivable_journal_id.id
        deferred_receivable = self.env.company.deferred_receivable_id.id
        revenue_processing_fee_ac = self.env.company.revenue_processing_fee_account_id.id

        if self.env.context.get('active_ids') and self.env.context.get('active_model') == 'gift.contribution.line':
            contributions = self.env['gift.contribution.line'].browse(self.env.context['active_ids']).filtered(lambda x:x.state != 'entry_created')
        else:
            contributions = self
        for rec in contributions:
            if rec.sale_entry_id.state != 'posted':
                if not rec.payment_gateway_id:
                    raise UserError(
                        _("Missing Payment Gateway!"))
                if rec.currency_id != self.env.company.currency_id and rec.payment_gateway_id:
                    company = self.env['res.company'].search([('currency_id', '=', rec.currency_id.id)], limit=1)
                    int_revenue_processing_fee_ac = company.sudo().revenue_processing_fee_account_id.sudo().id
                    int_receivable_journal = rec.payment_gateway_id.partner_id.sudo().with_company(
                        company).group_gift_journal_id.id
                    int_checkout_acc_id = rec.payment_gateway_id.partner_id.sudo().with_company(company).checkout_account_id.id
                    int_tax_output_ac_id = rec.payment_gateway_id.partner_id.sudo().with_company(
                        company).tax_output_account_id.id
                    int_deferred_receivable = company.sudo().deferred_receivable_id.id
                    if int_receivable_journal and int_revenue_processing_fee_ac and int_checkout_acc_id and int_tax_output_ac_id and int_deferred_receivable:
                        int_vals = []
                        int_vals.append(
                            (0, 0, {
                                'name': 'Receivable from Checkout',
                                'account_id': int_checkout_acc_id,
                                'partner_id': rec.payment_gateway_id.partner_id.id,
                                'debit': rec.amount + rec.process_fees + rec.vat_amount,
                                'credit': 0.00,
                                'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                'amount_currency': rec.amount + rec.process_fees + rec.vat_amount,
                            }))

                        int_vals.append(
                            (0, 0, {
                                'name': 'Revenue - Processing Fee',
                                'account_id': int(int_revenue_processing_fee_ac),
                                'debit': 0.00,
                                'credit': rec.process_fees,
                                'partner_id': rec.payment_gateway_id.partner_id.id,
                                'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                'amount_currency': -1 * rec.process_fees,
                            }))
                        int_vals.append(
                            (0, 0, {
                                'name': 'VAT Output',
                                'account_id': int(int_tax_output_ac_id),
                                'debit': 0.00,
                                'credit': rec.vat_amount,
                                'partner_id': rec.payment_gateway_id.partner_id.id,
                                'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                'amount_currency': -1 * rec.vat_amount,

                            })),
                        int_vals.append(
                            (0, 0, {
                                'name': 'Deferred Receivable',
                                'account_id': int(int_deferred_receivable),
                                'debit': 0.00,
                                'credit': rec.amount,
                                'partner_id': rec.payment_gateway_id.partner_id.id,
                                'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                'amount_currency': -1 * rec.amount,
                            }))

                        int_entry = self.env['account.move'].sudo().with_context(default_company_id=company.id).with_company(
                            company).create({
                            'move_type': 'entry',
                            'is_ygg_entry': True,
                            'ref': rec.contribution_line_id.title + " - " + rec.name + " [Recording of receivable on the basis of payment report in "+company.name+"]" if rec.contribution_line_id.title else rec.name + " [Recording of receivable on the basis of payment report in "+company.name+"]",
                            'journal_id': int(int_receivable_journal),
                            'date': rec.contribution_line_id.created_on.date(),
                            'group_gift_id': rec.contribution_line_id.id,
                            'line_ids': int_vals,
                            'company_id': company.id,
                        })
                        if rec.sale_entry_id.sudo():
                                rec.sale_entry_id.sudo().button_draft()
                                rec.sale_entry_id.sudo().button_cancel()
                        rec.sale_entry_id = int_entry.sudo().id
                        rec.inter_company = True
                        rec.contribution_line_id.move_ids |= int_entry.sudo()
                        rec.state = 'entry_created'

                    else:
                        raise UserError(
                        _("Missing Accounts!"))
                else:
                    if rec.payment_gateway_id.partner_id:
                        if not rec.payment_gateway_id.partner_id.group_gift_gateway_fee_ac_id:
                            raise UserError('Missing accounts!')
                        if rec.payment_gateway_id.partner_id.group_gift_gateway_fee_ac_id.id and deferred_receivable and rec.payment_gateway_id.partner_id.checkout_account_id and rec.payment_gateway_id.partner_id.tax_account_id:
                            tot_amount = rec.amount
                            tot_payment_gateway_fees = rec.process_fees
                            total_tax_amount = rec.vat_amount
                            if rec.payment_gateway_id.partner_id.base_currency_id.id != self.env.company.currency_id.id:
                                base_tot_amount = self.env.company.currency_id._convert(
                                    tot_amount, rec.payment_gateway_id.partner_id.base_currency_id, self.env.company,
                                    rec.contribution_line_id.created_on.date())
                                base_tot_payment_gateway_fees = self.env.company.currency_id._convert(
                                    tot_payment_gateway_fees, rec.payment_gateway_id.partner_id.base_currency_id, self.env.company,
                                    rec.contribution_line_id.created_on.date())
                                base_total_tax_amount = self.env.company.currency_id._convert(
                                    total_tax_amount, rec.payment_gateway_id.partner_id.base_currency_id, self.env.company,
                                    rec.contribution_line_id.created_on.date())
                            else:
                                base_tot_amount = tot_amount
                                base_tot_payment_gateway_fees = tot_payment_gateway_fees
                                base_total_tax_amount = total_tax_amount
                            vals = []
                            tax_output_ac_id = rec.payment_gateway_id.partner_id.with_company(self.env.company).tax_output_account_id.id
                            tot = tot_payment_gateway_fees + total_tax_amount
                            b_tot = base_tot_payment_gateway_fees + base_total_tax_amount
                            vals.append(
                                (0, 0, {
                                    'name': 'Receivable from Checkout',
                                    'account_id': rec.payment_gateway_id.partner_id.with_company(self.env.company).checkout_account_id.id,
                                    'partner_id': rec.payment_gateway_id.partner_id.id,
                                    'debit': tot_amount + tot,
                                    'credit': 0.00,
                                    'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                    'amount_currency': base_tot_amount + b_tot,
                                }))

                            vals.append(
                                (0, 0, {
                                    'name': 'Revenue - Processing Fee',
                                    'account_id': int(revenue_processing_fee_ac),
                                    'debit': 0.00,
                                    'credit': tot_payment_gateway_fees,
                                    'partner_id': rec.payment_gateway_id.with_company(self.env.company).partner_id.id,
                                    'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                    'amount_currency': -1 * base_tot_payment_gateway_fees,
                                }))
                            vals.append(
                                (0, 0, {
                                    'name': 'VAT Output',
                                    'account_id': int(tax_output_ac_id),
                                    'debit': 0.00,
                                    'credit': total_tax_amount,
                                    'partner_id': rec.payment_gateway_id.with_company(self.env.company).partner_id.id,
                                    'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                    'amount_currency': -1 * base_total_tax_amount,

                                })),
                            vals.append(
                                (0, 0, {
                                    'name': 'Deferred Receivable',
                                    'account_id': int(deferred_receivable),
                                    'debit': 0.00,
                                    'credit': tot_amount,
                                    'partner_id': rec.payment_gateway_id.partner_id.id,
                                    'currency_id': rec.payment_gateway_id.partner_id.base_currency_id.id,
                                    'amount_currency': -1 * base_tot_amount,
                                }))

                            entry_1 = self.env['account.move'].sudo().create({
                                'move_type': 'entry',
                                'is_ygg_entry': True,
                                'ref': (rec.contribution_line_id.title + " - " + rec.name + " [Recording of receivable on the basis of payment report in "+rec.env.company.name+"]") if rec.contribution_line_id else (rec.name + " [Recording of receivable on the basis of payment report in "+rec.env.company.name+"]"),
                                'journal_id': int(receivable_journal),
                                'date': rec.created_on.date() if rec.created_on else date.today(),
                                'group_gift_id': rec.contribution_line_id.id,
                                'line_ids': vals,
                                'company_id':self.env.company.id
                            })
                            if rec.sale_entry_id.sudo():
                                rec.sale_entry_id.sudo().button_draft()
                                rec.sale_entry_id.sudo().button_cancel()
                            rec.sale_entry_id = entry_1.sudo().id
                            rec.state = 'entry_created'
                        else:
                            raise UserError('Missing accounts!')

    def action_reset(self):
        self.sudo().sale_entry_id.sudo().button_draft()
        self.sudo().sale_entry_id.sudo().button_cancel()
        self.sudo().sale_entry_id = False
        self.state = 'contributed'
        self.inter_company = False

    # @api.model
    # def create(self, vals):
    #     result = super(ContributionLine, self).create(vals)
    #     if result.state == 'contributed':
    #         result.create_sale_entry()
    #     return result


    # @api.model
    # def create(self, vals):
    #     result = super(ContributionLine, self).create(vals)
    #     company = self.env['res.company'].search([('country_id', '=', result.contribution_line_id.country_id.id),
    #                                               ('currency_id', '=', result.contribution_line_id.currency_id.id)],
    #                                              limit=1)
    #     receivable_journal = self.env.company.with_company(company).receivable_journal_id.id
    #     deferred_receivable = self.env.company.with_company(company).deferred_receivable_id.id
    #     revenue_processing_fee_ac = self.env.company.with_company(company).revenue_processing_fee_account_id.id
    #     if vals.get('state') == 'contributed':
    #         if result.payment_gateway_id.partner_id.with_company(
    #                 company).checkout_account_id and result.payment_gateway_id.partner_id.with_company(
    #                 company).group_gift_gateway_fee_ac_id.id and result.payment_gateway_id.partner_id.with_company(
    #                 company).tax_account_id and deferred_receivable:
    #             tot_amount = result.amount
    #             tot_payment_gateway_fees = result.process_fees
    #             total_tax_amount = result.vat_amount
    #             if self.env.company.currency_id != result.currency_id:
    #                 tot_amount = result.currency_id._convert(
    #                     result.amount, self.env.company.currency_id, self.env.company,
    #                     result.contribution_line_id.created_on.date())
    #                 tot_payment_gateway_fees = result.currency_id._convert(
    #                     result.process_fees, self.env.company.currency_id, self.env.company,
    #                     result.contribution_line_id.created_on.date())
    #                 total_tax_amount = result.currency_id._convert(
    #                     result.vat_amount, self.env.company.currency_id, self.env.company,
    #                     result.contribution_line_id.created_on.date())
    #             if result.payment_gateway_id.partner_id.base_currency_id != self.env.company.currency_id.id:
    #                 base_tot_amount = self.env.company.currency_id._convert(
    #                     tot_amount, result.payment_gateway_id.partner_id.base_currency_id, self.env.company,
    #                     result.contribution_line_id.created_on.date())
    #                 base_tot_payment_gateway_fees = self.env.company.currency_id._convert(
    #                     tot_payment_gateway_fees, result.payment_gateway_id.partner_id.base_currency_id,
    #                     self.env.company, result.contribution_line_id.created_on.date())
    #                 base_total_tax_amount = self.env.company.currency_id._convert(
    #                     total_tax_amount, result.payment_gateway_id.partner_id.base_currency_id, self.env.company,
    #                     result.contribution_line_id.created_on.date())
    #             else:
    #                 base_tot_amount = tot_amount
    #                 base_tot_payment_gateway_fees = tot_payment_gateway_fees
    #                 base_total_tax_amount = total_tax_amount
    #             vals = []
    #             tax_ac_id = result.payment_gateway_id.partner_id.with_company(company).tax_account_id.id
    #             tot = tot_payment_gateway_fees + total_tax_amount
    #             b_tot = base_tot_payment_gateway_fees + base_total_tax_amount
    #             vals.append(
    #                 (0, 0, {
    #                     'name': 'Receivable from Checkout',
    #                     'account_id': result.payment_gateway_id.partner_id.with_company(company).checkout_account_id.id,
    #                     'partner_id': result.payment_gateway_id.partner_id.id,
    #                     'debit': tot_amount + tot,
    #                     'credit': 0.00,
    #                     'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                     'amount_currency': base_tot_amount + b_tot,
    #                 }))
    #
    #             vals.append(
    #                 (0, 0, {
    #                     'name': 'Revenue - Processing Fee',
    #                     'account_id': int(revenue_processing_fee_ac),
    #                     'debit': 0.00,
    #                     'credit': tot_payment_gateway_fees,
    #                     'partner_id': result.payment_gateway_id.partner_id.id,
    #                     'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                     'amount_currency': -1 * base_tot_payment_gateway_fees,
    #                 }))
    #             vals.append(
    #                 (0, 0, {
    #                     'name': 'VAT Output',
    #                     'account_id': int(tax_ac_id),
    #                     'debit': 0.00,
    #                     'credit': total_tax_amount,
    #                     'partner_id': result.payment_gateway_id.partner_id.id,
    #                     'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                     'amount_currency': -1 * base_total_tax_amount,
    #
    #                 })),
    #             vals.append(
    #                 (0, 0, {
    #                     'name': 'Deferred Receivable',
    #                     'account_id': int(deferred_receivable),
    #                     'debit': 0.00,
    #                     'credit': tot_amount,
    #                     'partner_id': result.payment_gateway_id.partner_id.id,
    #                     'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                     'amount_currency': -1 * base_tot_amount,
    #                 }))
    #             entry_1 = self.env['account.move'].with_company(company).create({
    #                 'move_type': 'entry',
    #                 'is_ygg_entry': True,
    #                 'ref': result.contribution_line_id.title + " - " + result.name + " [Recording of receivable on the basis of payment report]",
    #                 'journal_id': int(receivable_journal),
    #                 'date': result.contribution_line_id.created_on.date(),
    #                 'group_gift_id': result.contribution_line_id.id,
    #                 'line_ids': vals,
    #             })
    #
    #             if result.currency_id != self.env.company.currency_id:
    #                 company = self.env['res.company'].search([('currency_id', '=', self.currency_id.id)], limit=1)
    #                 int_revenue_processing_fee_ac = company.sudo().revenue_processing_fee_account_id.sudo().id
    #                 int_receivable_journal = result.payment_gateway_id.partner_id.sudo().with_company(
    #                     company).group_gift_journal_id.id
    #                 int_checkout_acc_id = result.payment_gateway_id.partner_id.sudo().with_company(
    #                     company).checkout_account_id.id
    #                 int_tax_output_ac_id = result.payment_gateway_id.partner_id.sudo().with_company(
    #                     company).tax_output_account_id.id
    #                 int_deferred_receivable = company.sudo().deferred_receivable_id.id
    #                 int_vals = []
    #                 int_vals.append(
    #                     (0, 0, {
    #                         'name': 'Receivable from Checkout',
    #                         'account_id': int_checkout_acc_id,
    #                         'partner_id': result.payment_gateway_id.partner_id.id,
    #                         'debit': result.amount + result.process_fees + result.vat_amount,
    #                         'credit': 0.00,
    #                         'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                         'amount_currency': result.amount + result.process_fees + result.vat_amount,
    #                     }))
    #
    #                 int_vals.append(
    #                     (0, 0, {
    #                         'name': 'Revenue - Processing Fee',
    #                         'account_id': int(int_revenue_processing_fee_ac),
    #                         'debit': 0.00,
    #                         'credit': result.process_fees,
    #                         'partner_id': result.payment_gateway_id.partner_id.id,
    #                         'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                         'amount_currency': -1 * result.process_fees,
    #                     }))
    #                 int_vals.append(
    #                     (0, 0, {
    #                         'name': 'VAT Output',
    #                         'account_id': int(int_tax_output_ac_id),
    #                         'debit': 0.00,
    #                         'credit': result.vat_amount,
    #                         'partner_id': result.payment_gateway_id.partner_id.id,
    #                         'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                         'amount_currency': -1 * result.vat_amount,
    #
    #                     })),
    #                 int_vals.append(
    #                     (0, 0, {
    #                         'name': 'Deferred Receivable',
    #                         'account_id': int(int_deferred_receivable),
    #                         'debit': 0.00,
    #                         'credit': result.amount,
    #                         'partner_id': result.payment_gateway_id.partner_id.id,
    #                         'currency_id': result.payment_gateway_id.partner_id.base_currency_id.id,
    #                         'amount_currency': -1 * result.amount,
    #                     }))
    #
    #                 int_entry = self.env['account.move'].sudo().with_context(
    #                     default_company_id=company.id).with_company(company).create({
    #                     'move_type': 'entry',
    #                     'is_ygg_entry': True,
    #                     'ref': result.contribution_line_id.title + " - " + result.name + " [Recording of receivable on the basis of payment report]",
    #                     'journal_id': int(int_receivable_journal),
    #                     'date': result.contribution_line_id.created_on.date(),
    #                     'group_gift_id': result.contribution_line_id.id,
    #                     'line_ids': int_vals,
    #                     'company_id': company.id,
    #                 })
    #                 result.contribution_line_id.move_ids |= int_entry.sudo()
    #
    #             if result.sale_entry_id:
    #                 result.sale_entry_id.button_draft()
    #                 result.sale_entry_id.button_cancel()
    #             result.sale_entry_id = entry_1.id
    #     return result
