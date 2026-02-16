import datetime

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class GroupGiftOrders(models.Model):
    _name = 'group.gift.orders'
    _rec_name = 'organizerrecipientbase_ptr_id'
    _order = 'id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    organizerrecipientbase_ptr_id = fields.Char('Order ID')
    ygg_record_id = fields.Integer("YGG Record Id", copy=False)
    ygg_db_name = fields.Char("YGG DB Name")
    created_on = fields.Date("Created On")
    modified_on = fields.Date("Modified On")
    title = fields.Char("Title")
    scheduled_on = fields.Date('Scheduled On')
    description = fields.Char("Description")
    amount = fields.Float("Amount")
    photo = fields.Binary("Photo")
    create_request_data = fields.Char("Create Request Data")
    platform = fields.Char("Platform")
    contribution_visibility = fields.Boolean("Contribution Visibility")
    create_by_id = fields.Many2one('res.partner', "Created By")
    brand_id = fields.Many2one('product.product', "Brand")
    country_id = fields.Many2one('res.country', "Country")
    currency_id = fields.Many2one('res.currency', "Order Currency")
    illustration_id = fields.Integer("Illustration")
    fulfilled_on = fields.Datetime("Date Added")
    occasion_id = fields.Integer("Occasion")
    code = fields.Char("Code")
    expired_on = fields.Datetime("Expired On")
    fulfilled_gift_id = fields.Integer("Fulfilled Gift")
    status = fields.Selection(
        [("open", "Open"), ("progress", "Progress"), ("sent", "Sent"), ("utilized", "Utilized"), ("utilised", "Utilised"), ("closed", "Closed"), ("deleted", "Deleted"), ("expired", "expired")],
        string='Status')
    utilized_on = fields.Date("Utilized On")
    is_scheduled = fields.Boolean("Is Scheduled")
    ecom_reference_id = fields.Char("Ecom Reference")
    order_line = fields.One2many('gift.contribution.line', 'contribution_line_id',
                                 string="Order Line", copy=True, ondelete="cascade", domain=[('state', 'in', ['contributed', 'entry_created', 'entry_posted'])])
    db_name = fields.Char("DB Name")
    corporate_id = fields.Many2one('res.partner', 'Corporate', domain="[('customer_rank', '>', 0)]")
    payment_provider_id = fields.Many2one('payment.provider', 'Payment Provider')
    journal_id = fields.Many2one('account.journal', 'Journal')
    tax_id = fields.Many2one('account.tax', "Tax")
    revenue_processing_fee = fields.Float("Revenue Processing Fee", compute='compute_revenue_amount', store=True)
    is_journal_created = fields.Boolean('Is Journal', copy=False)
    is_payment_registered = fields.Boolean('Is Payment Registered', copy=False, compute="check_payment_registered")
    is_intercompany = fields.Boolean('Is InterCompany', compute='compute_inter_company')
    company_id = fields.Many2one('res.company')
    check_company = fields.Boolean(compute="compute_company")
    move_ids = fields.Many2many('account.move', copy=False)

    order_status = fields.Selection([('unaccounted', 'Unaccounted'),
                                     ('draft', 'Draft'),
                                     ('partial', 'Partially Accounted'),
                                     ('accounted', 'Accounted'),
                                     ('contribution_partially', 'Contribution Partially Accounted'),
                                     ('contribution_accounted', 'Contribution Accounted'),
                                     ('paid', 'Paid')],
                                    string='Order Status', default='unaccounted')

    amount_total = fields.Monetary(compute="compute_amount", string="Total Amount")
    amount_service_charge = fields.Monetary(compute="compute_amount", string="Total Service Charge")
    amount_tax = fields.Monetary(compute="compute_amount", string="Total VAT Amount")
    amount_commission_amount = fields.Monetary(compute="compute_amount", string="Total Commission Amount")
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    return_picking_id = fields.Many2one("stock.picking", string="Return Picking", copy=False)
    gift_value_aed = fields.Float("Gift Value (AED)", compute="compute_gift_value_aed")

    @api.depends("order_line.amount_in_aed")
    def compute_gift_value_aed(self):
        for rec in self:
            rec.gift_value_aed = sum(rec.order_line.mapped("amount_in_aed"))

    def action_view_contributions(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contributions',
            'view_mode': 'tree,form',
            'res_model': 'gift.contribution.line',
            'domain': [('id', 'in', self.order_line.ids)],
            'context': "{'create': False}",
        }

    @api.depends('order_line', 'order_line.move_id')
    def check_payment_registered(self):
        for rec in self:
            contributed_lines = rec.order_line.filtered(lambda x: x.state in ['contributed', 'entry_created', 'entry_posted'])
            if all(x.move_id.state == 'posted' for x in contributed_lines):
                rec.is_payment_registered = True
            else:
                rec.is_payment_registered = False

    def action_view_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.picking_id.sudo().id
        return action

    def create_picking(self):
        for rec in self:
            out_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1)
            out_picking = self.env['stock.picking'].sudo().create({
                'location_id': out_pick.sudo().default_location_src_id.id,
                'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                'picking_type_id': out_pick.sudo().id,
                'origin': rec.title,
                'immediate_transfer': False,
                'company_id': out_pick.company_id.id,

            })
            for line in rec.order_line:
                self.env['stock.move'].sudo().create({
                    'name': line.brand_id.name,
                    'product_id': line.brand_id.id,
                    'product_uom_qty': 1,
                    'quantity_done': 1,
                    'picking_id': out_picking.id,
                    'picking_type_id': out_pick.sudo().id,
                    'location_id': out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.picking_id = out_picking.id

    def action_view_ret_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.picking_id.sudo().id
        return action

    def create_return(self):
        for rec in self:
            ret_out_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'outgoing'), ('company_id', '=', self.env.company.id)], limit=1).return_picking_type_id
            out_picking = self.env['stock.picking'].sudo().create({
                'location_id': ret_out_pick.sudo().default_location_src_id.id,
                'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                'picking_type_id': ret_out_pick.sudo().id,
                'origin': 'Return of ' + rec.picking_id.name,
                'immediate_transfer': False,
                'company_id': ret_out_pick.company_id.id,

            })
            for line in rec.order_line:
                self.env['stock.move'].sudo().create({
                    'name': line.brand_id.name,
                    'product_id': line.brand_id.id,
                    'product_uom_qty': 1,
                    'quantity_done': 1,
                    'picking_id': out_picking.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.return_picking_id = out_picking.id

    @api.depends('order_line', 'order_line.amount', 'order_line.vat_amount')
    @api.onchange('order_line', 'order_line.amount', 'order_line.vat_amount')
    def compute_amount(self):
        for rec in self:
            amount_total = 0
            amount_service_charge = 0
            amount_tax = 0
            amount_commission_amount = 0
            for line in rec.order_line.filtered(lambda x: x.state in ['contributed', 'entry_created', 'entry_posted']):
                if line.currency_id != line.contribution_line_id.currency_id:
                    amount_total += line.currency_id._convert(line.amount, line.contribution_line_id.currency_id, self.env.company, line.contribution_line_id.created_on.date() or fields.Date.today())
                    amount_service_charge += line.currency_id._convert(line.process_fees, line.contribution_line_id.currency_id, self.env.company, line.contribution_line_id.created_on.date() or fields.Date.today())
                    amount_tax += line.currency_id._convert(line.vat_amount, line.contribution_line_id.currency_id, self.env.company, line.contribution_line_id.created_on.date() or fields.Date.today())
                    amount_commission_amount += line.currency_id._convert(line.commission_amount, line.contribution_line_id.currency_id, self.env.company, line.contribution_line_id.created_on.date() or fields.Date.today())
                else:
                    amount_total += line.amount
                    amount_service_charge += line.process_fees
                    amount_tax += line.vat_amount
                    amount_commission_amount += line.commission_amount
            rec.amount_total = amount_total
            rec.amount_service_charge = amount_service_charge
            rec.amount_tax = amount_tax
            rec.amount_commission_amount = amount_commission_amount

    @api.onchange('country_id', 'currency_id', 'is_journal_created', 'order_line.sale_entry_id')
    @api.depends('country_id', 'currency_id', 'is_journal_created', 'order_line.sale_entry_id')
    def compute_company(self):
        for rec in self:
            rec.check_company = False
            move_ids = rec.sudo().move_ids.sudo().ids
            line_move_ids = rec.order_line.sudo().mapped('sale_entry_id').ids
            line_moves = self.env['account.move'].sudo().browse(line_move_ids)
            all_moves = move_ids + line_move_ids
            moves = self.env['account.move'].browse(all_moves)
            if any(m.state in ['draft'] for m in moves):
                rec.write({'order_status': 'draft'})
            elif rec.is_payment_registered and rec.is_journal_created and all(m.state in ['posted', 'cancel'] for m in moves):
                rec.write({'order_status': 'paid'})
            elif all(m.state in ['cancel'] for m in rec.sudo().move_ids) and rec.sudo().move_ids:
                rec.write({'order_status': 'contribution_accounted'})
            elif all(m.state in ['posted'] for m in rec.sudo().move_ids) and rec.sudo().move_ids:
                rec.write({'order_status': 'accounted'})
            elif all(m.state in ['draft'] for m in rec.sudo().move_ids) and rec.sudo().move_ids:
                rec.write({'order_status': 'draft'})
            elif any(m.state not in ['posted', 'cancel'] for m in rec.sudo().move_ids) and rec.sudo().move_ids:
                rec.write({'order_status': 'partial'})
            elif all(m.state in ['posted'] for m in line_moves) and line_moves and not rec.sudo().move_ids:
                rec.write({'order_status': 'contribution_accounted'})
            elif all(m.state in ['draft'] for m in line_moves) and line_moves and not rec.sudo().move_ids:
                rec.write({'order_status': 'draft'})
            elif any(m.state in ['posted'] for m in line_moves) and line_moves and not rec.sudo().move_ids:
                rec.write({'order_status': 'contribution_partially'})
            else:
                rec.write({'order_status': 'unaccounted'})
            company = self.env['res.company'].search([('country_id', '=', rec.country_id.id), ('currency_id', '=', rec.currency_id.id)], limit=1)
            if company.is_inr:
                rec.company_id = self.env["res.company"].search([(
                    "is_uae", "=", True
                )], limit=1).id
            else:
                rec.company_id = company.id or False

    @api.model
    def create(self, values):
        if values.get('country_id') and values.get('currency_id'):
            company = self.env['res.company'].search([('country_id', '=', values.get('country_id')), ('currency_id', '=', values.get('currency_id'))], limit=1)
            values['company_id'] = company.id

        key = "ygg_record_id"
        if pk := values.get(key):
            values["organizerrecipientbase_ptr_id"] = "ECMGRPGFT_%s" % pk
        result = super(GroupGiftOrders, self).create(values)
        return result

    def action_reset(self):
        move_ids = self.sudo().move_ids
        line_moves = self.order_line.sudo().mapped('sale_entry_id')
        for m in move_ids:
            if m.id not in line_moves.sudo().ids:
                m.sudo().button_draft()
                m.sudo().button_cancel()
        self.create_return()
        self.write({
            'is_journal_created': False,
            'move_ids': False,
        })

    @api.depends('order_line')
    def compute_revenue_amount(self):
        for i in self:
            if i.order_line:
                i.revenue_processing_fee = sum(i.order_line.mapped('process_fees'))
            else:
                i.revenue_processing_fee = 0

    @api.depends('order_line', 'company_id')
    def compute_inter_company(self):
        for i in self:
            if i.order_line:
                currencies = i.order_line.mapped('currency_id')
                is_same_company = any(cur.id != self.env.company.currency_id.id for cur in currencies)
                if is_same_company:
                    i.is_intercompany = True
                else:
                    i.is_intercompany = False
            else:
                i.is_intercompany = False

    @api.onchange('payment_gateway_id')
    def onchange_provider_gateway(self):
        if self.payment_gateway_id:
            self.corporate_id = self.payment_gateway_id.partner_id.id

    def action_confirm_order(self):
        for i in self.env['group.gift.orders'].browse(self.env.context.get('active_ids')):
            contributed_lines = i.order_line.filtered(lambda x: x.state in ['contributed', 'entry_created', 'entry_posted'])
            if i.is_journal_created:
                raise UserError('Some orders have already created entries!')
            if any(x.sudo().sale_entry_id.state not in ['posted', 'canceled'] and x.currency_id == i.currency_id for x in contributed_lines):
                raise UserError('You cannot confirm the order without posting sales entries!')
            sales_journal_id = self.env.company.sales_journal_id.id
            group_gift_sale_account_id = self.env.company.sale_journal.id
            inter_company_journal_id = self.env.company.inter_company_journal_id.id
            inter_company_account_id = self.env.company.inter_company_account_id.id

            payment_gateway = i.order_line.mapped('payment_gateway_id')
            partners = payment_gateway.mapped('partner_id')

            if not partners:
                raise UserError(('Payment Gateway partner is missing!'))

            entry_3 = {
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': i.title + "[Recording of sales in "+self.env.company.name+"]",
                'journal_id': int(sales_journal_id),
                'date': i.created_on.date(),
                'group_gift_id': i.id,
            }

            entry_5 = {
                'move_type': 'entry',
                # 'is_ygg_entry': True,
                'ref': i.title + "[Recording of Cost in "+self.env.company.name+"]",
                'journal_id': int(sales_journal_id),
                'date': i.created_on.date(),
                'group_gift_id': i.id,
            }
            entry_list_3 = []
            entry_list_5 = []
            for p in partners:
                partner_lines = i.order_line.filtered(lambda x: x.payment_gateway_id.partner_id.id == p.id and x.state in ['contributed', 'entry_created', 'entry_posted'] and x.currency_id == self.env.company.currency_id)
                if partner_lines:
                    total_amount = 0
                    currency = partner_lines.mapped('currency_id')
                    for cur in currency:
                        cur_lines = partner_lines.filtered(lambda x: x.currency_id.id == cur.id)
                        for line in cur_lines:
                            if cur != self.env.company.currency_id:
                                total_amount += cur._convert(
                                    line.amount, self.env.company.currency_id, self.env.company, i.created_on.date())
                            else:
                                total_amount += line.amount

            for p in partners:
                partner_lines = i.order_line.filtered(lambda x: x.payment_gateway_id.partner_id.id == p.id and x.state in ['contributed', 'entry_created', 'entry_posted'])
                if partner_lines:
                    total_amount = 0
                    currency = partner_lines.mapped('currency_id')
                    for cur in currency:
                        cur_lines = partner_lines.filtered(lambda x: x.currency_id.id == cur.id)
                        for line in cur_lines:
                            if cur != self.env.company.currency_id:
                                total_amount += cur._convert(
                                    line.amount, self.env.company.currency_id, self.env.company, i.created_on.date())
                            else:
                                total_amount += line.amount

                    b_total_amount = total_amount
                    if p.base_currency_id != self.env.company.currency_id:
                        b_total_amount = self.env.company.currency_id._convert(
                            total_amount, p.base_currency_id, self.env.company, i.created_on.date())

                    entry_list_3.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': p.with_company(self.env.company).advance_checkout_ac_id.id,
                            'partner_id': p.id,
                            'debit': total_amount,
                            'credit': 0.0,
                            'currency_id': p.base_currency_id.id,
                            'amount_currency': b_total_amount,
                        }))
                    entry_list_3.append((0, 0, {
                        'name': 'Group Gift Sale',
                        'account_id': int(group_gift_sale_account_id),
                        'partner_id': p.id,
                        'credit': total_amount,
                        'debit': 0.0,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': -1 * b_total_amount,
                    }))

                    entry_list_5.append((0, 0, {
                        'name': 'Cost of Sale' + i.title,
                        'account_id': self.env.company.cost_sale_acc_id.id,
                        'partner_id': p.id,
                        'credit': 0.0,
                        'debit': total_amount,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': b_total_amount,

                    }))
                    entry_list_5.append((0, 0, {
                        'name': 'Control Vendor' + i.title,
                        'account_id': p.get_currency_account('clearing'),
                        'partner_id': p.id,
                        'credit': total_amount,
                        'debit': 0.0,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': -1 * b_total_amount,
                    }))

                # Intercompany

            if i.is_intercompany:
                currencies = i.order_line.filtered(lambda x: x.currency_id.id != self.env.company.currency_id.id).mapped('currency_id')
                for cur in currencies:
                    cur_lines = i.order_line.filtered(lambda x: x.currency_id.id == cur.id)
                    company = self.env['res.company'].search([('currency_id', '=', cur.id)], limit=1)
                    checkout_amount = sum(cur_lines.mapped('amount'))
                    com_checkout_amount = checkout_amount
                    int_deferred_receivable = company.sudo().deferred_receivable_id.id
                    int_deferred_journal_id = company.sudo().deferred_journal_id.id
                    inter_company_account_id = self.env.company.inter_company_account_id.id
                    if cur.id != self.env.company.currency_id.id:
                        com_checkout_amount = cur._convert(checkout_amount, self.env.company.currency_id, self.env.company, i.created_on.date() or fields.Date.today())

                    int_vals = []
                    int_vals.append((0, 0, {
                        'name': 'Intercompany with ' + str(company.name),
                        'account_id': int(inter_company_account_id),
                        'debit': com_checkout_amount,
                        'credit': 0.0,
                        'currency_id': cur.id,
                        'amount_currency': checkout_amount,
                    }))
                    int_vals.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': i.company_id.sudo().advance_checkout_ac_id.id,
                            'credit': com_checkout_amount,
                            'debit': 0.0,
                            'currency_id': cur.id,
                            'amount_currency': -1 * checkout_amount,
                        }))

                    inter_com_entry = self.env['account.move'].create({
                        'move_type': 'entry',
                        'is_ygg_entry': True,
                        'ref': i.title + "[Intercompany Entries based on owner entity of the retailer in  "+self.env.company.name+"]",
                        'journal_id': int(inter_company_journal_id),
                        'date': i.created_on.date(),
                        'group_gift_id': i.id,
                        'line_ids': int_vals,
                    })
                    i.move_ids |= inter_com_entry

                    int_vals1 = []

                    int_vals1.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': company.sudo().advance_checkout_ac_id.id,
                            'debit': checkout_amount,
                            'credit': 0.0,
                            'currency_id': cur.id,
                            'amount_currency': checkout_amount,
                        }))

                    int_vals1.append((0, 0, {
                        'name': 'Intercompany with ' + str(i.company_id.name),
                        'account_id': company.sudo().inter_company_account_id.id,
                        'credit': checkout_amount,
                        'debit': 0.0,
                        'currency_id': cur.id,
                        'amount_currency': -checkout_amount,
                    }))

                    inter_com_entry1 = self.env['account.move'].sudo().with_context(default_company_id=company.id).with_company(company).create({
                        'move_type': 'entry',
                        'is_ygg_entry': True,
                        'ref': i.title + "[Intercompany Entries based on owner entity of the retailer in "+company.name+"]",
                        'journal_id': company.sudo().inter_company_journal_id.sudo().id,
                        'date': i.created_on.date(),
                        'company_id': company.id,
                        'line_ids': int_vals1,
                    })
                    i.move_ids |= inter_com_entry1.sudo()

                    deff_vals = []
                    deff_vals.append(
                        (0, 0, {
                            'name': 'Deferred Receivable',
                            'account_id': int(int_deferred_receivable),
                            'debit': checkout_amount,
                            'credit': 0.0,
                            'currency_id': cur.id,
                            'amount_currency': checkout_amount,
                        }))
                    deff_vals.append((0, 0, {
                        'name': 'Advance from Checkout - Group Gift',
                        'account_id': company.sudo().advance_checkout_ac_id.id,
                        'credit': checkout_amount,
                        'debit': 0.0,
                        'currency_id': cur.id,
                        'amount_currency': -1 * checkout_amount,
                    }))

                    int_deff_entry = self.env['account.move'].sudo().with_context(
                        default_company_id=company.id).with_company(company).create({
                        'move_type': 'entry',
                        'is_ygg_entry': True,
                        'ref': i.title + "[Movement of balance from deferred account in " + company.name + "]",
                        'journal_id': int(int_deferred_journal_id),
                        'date': i.created_on.date(),
                        'group_gift_id': i.id,
                        'line_ids': deff_vals,
                    })
                    i.move_ids |= int_deff_entry.sudo()
            entry_3['line_ids'] = entry_list_3
            entry_5['line_ids'] = entry_list_5

            if entry_3['line_ids']:
                entry_3 = self.env['account.move'].create(entry_3)
                i.move_ids |= entry_3
            if entry_5['line_ids']:
                entry_5 = self.env['account.move'].create(entry_5)
                i.move_ids |= entry_5

            i.create_picking()
            i.return_picking_id = False
            i.is_journal_created = True

    def action_confirm(self):
        for i in self:
            contributed_lines = i.order_line.filtered(lambda x: x.state in ['contributed', 'entry_created', 'entry_posted'])
            if any(x.sudo().sale_entry_id.state not in ['posted', 'canceled'] and x.currency_id == i.currency_id for x in contributed_lines):
                raise UserError('You cannot confirm the order without posting sales entries!')

            inv_ids = self.order_line.mapped("inv_id")
            pg_import_ids = self.env["pg.import"].search([("order_id", "in", inv_ids)])

            # Ensure all contributions have import payment references
            if len(pg_import_ids) != len(inv_ids):
                raise UserError(
                    _(
                        "Please ensure all contributions have an import payment reference."
                    )
                )

            # Check if all related payments are posted
            gift_bulk_pay_ids = self.env["gift.bulk.pay"].search(
                [("contribution_ids", "in", self.order_line.ids)]
            )

            if not gift_bulk_pay_ids or any(
                pay.state != "posted" for pay in gift_bulk_pay_ids
            ):
                raise UserError(
                    _(
                        "All related imported payments must be posted. Please check again."
                    )
                )

            sales_journal_id = self.env.company.sales_journal_id.id
            group_gift_sale_account_id = self.env.company.sale_journal.id
            inter_company_journal_id = self.env.company.inter_company_journal_id.id
            inter_company_account_id = self.env.company.inter_company_account_id.id

            payment_gateway = i.order_line.mapped('payment_gateway_id')
            partners = payment_gateway.mapped('partner_id')

            if not partners:
                raise UserError(('Payment Gateway partner is missing!'))

            entry_3 = {
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': i.title + "[Recording of sales in "+self.env.company.name+"]",
                'journal_id': int(sales_journal_id),
                'date': i.created_on,
                'group_gift_id': i.id,
            }

            entry_5 = {
                'move_type': 'entry',
                # 'is_ygg_entry': True,
                'ref': i.title + "[Recording of Cost in "+self.env.company.name+"]",
                'journal_id': int(sales_journal_id),
                'date': i.created_on,
                'group_gift_id': i.id,
            }
            entry_list_3 = []
            entry_list_5 = []
            for p in partners:
                partner_lines = i.order_line.filtered(lambda x: x.payment_gateway_id.partner_id.id == p.id and x.state in ['contributed', 'entry_created', 'entry_posted'] and x.currency_id == self.env.company.currency_id)
                if partner_lines:
                    total_amount = 0
                    currency = partner_lines.mapped('currency_id')
                    for cur in currency:
                        cur_lines = partner_lines.filtered(lambda x: x.currency_id.id == cur.id)
                        for line in cur_lines:
                            if cur != self.env.company.currency_id:
                                total_amount += cur._convert(
                                    line.amount, self.env.company.currency_id, self.env.company, i.created_on.date())
                            else:
                                total_amount += line.amount

            for p in partners:
                partner_lines = i.order_line.filtered(lambda x: x.payment_gateway_id.partner_id.id == p.id and x.state in ['contributed', 'entry_created', 'entry_posted'])
                if partner_lines:
                    total_amount = 0
                    currency = partner_lines.mapped('currency_id')
                    for cur in currency:
                        cur_lines = partner_lines.filtered(lambda x: x.currency_id.id == cur.id)
                        for line in cur_lines:
                            if cur != self.env.company.currency_id:
                                total_amount += cur._convert(
                                    line.amount, self.env.company.currency_id, self.env.company, i.created_on.date())
                            else:
                                total_amount += line.amount

                    b_total_amount = total_amount
                    if p.base_currency_id != self.env.company.currency_id:
                        b_total_amount = self.env.company.currency_id._convert(
                            total_amount, p.base_currency_id, self.env.company, i.created_on.date())

                    entry_list_3.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': p.with_company(self.env.company).advance_checkout_ac_id.id,
                            'partner_id': p.id,
                            'debit': total_amount,
                            'credit': 0.0,
                            'currency_id': p.base_currency_id.id,
                            'amount_currency': b_total_amount,
                        }))
                    entry_list_3.append((0, 0, {
                        'name': 'Group Gift Sale',
                        'account_id': int(group_gift_sale_account_id),
                        'partner_id': p.id,
                        'credit': total_amount,
                        'debit': 0.0,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': -1 * b_total_amount,
                    }))

                    entry_list_5.append((0, 0, {
                        'name': 'Cost of Sale ' + i.title,
                        'account_id': self.env.company.cost_sale_acc_id.id,
                        'partner_id': p.id,
                        'credit': 0.0,
                        'debit': total_amount,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': b_total_amount,

                    }))
                    entry_list_5.append((0, 0, {
                        'name': 'Control Vendor ' + i.title,
                        'account_id': p.get_currency_account('clearing'),
                        'partner_id': p.id,
                        'credit': total_amount,
                        'debit': 0.0,
                        'currency_id': p.base_currency_id.id,
                        'amount_currency': -1 * b_total_amount,
                    }))

                # Intercompany

            if i.is_intercompany:
                currencies = i.sudo().order_line.filtered(lambda x: x.currency_id.id != self.env.company.currency_id.id).mapped('currency_id')
                for cur in currencies:
                    cur_lines = i.order_line.filtered(lambda x: x.currency_id.id == cur.id)
                    company = self.env['res.company'].search([('currency_id', '=', cur.id)], limit=1)
                    checkout_amount = sum(cur_lines.mapped('amount'))
                    com_checkout_amount = checkout_amount
                    inter_company_account_id = self.env.company.sudo().inter_company_account_id.id
                    inter_company_journal_id = self.env.company.inter_company_journal_id.id

                    if cur.id != self.env.company.currency_id.id:
                        com_checkout_amount = cur._convert(checkout_amount, self.env.company.currency_id, self.env.company, i.created_on.date() or fields.Date.today())

                    int_vals = []
                    int_vals.append((0, 0, {
                        'name': 'Intercompany with ' + str(company.name),
                        'account_id': int(inter_company_account_id),
                        'debit': com_checkout_amount,
                        'credit': 0.0,
                        'currency_id': cur.id,
                        'amount_currency': checkout_amount,
                    }))
                    int_vals.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': self.env.company.sudo().advance_checkout_ac_id.id,
                            'credit': com_checkout_amount,
                            'debit': 0.0,
                            'currency_id': cur.id,
                            'amount_currency': -1 * checkout_amount,
                        }))

                    inter_com_entry = self.env['account.move'].sudo().create({
                        'move_type': 'entry',
                        'is_ygg_entry': True,
                        'ref': i.title + "[Intercompany Entries based on owner entity of the retailer in  "+self.env.company.name+"]",
                        'journal_id': int(inter_company_journal_id),
                        'date': i.created_on.date(),
                        'group_gift_id': i.id,
                        'line_ids': int_vals,
                    })
                    i.move_ids |= inter_com_entry

                    int_vals1 = []

                    int_vals1.append(
                        (0, 0, {
                            'name': 'Advance from Checkout - Group Gift',
                            'account_id': company.sudo().advance_checkout_ac_id.id,
                            'debit': checkout_amount,
                            'credit': 0.0,
                            'currency_id': cur.id,
                            'amount_currency': checkout_amount,
                        }))

                    int_vals1.append((0, 0, {
                        'name': 'Intercompany with ' + str(i.company_id.name),
                        'account_id': company.sudo().inter_company_account_id.id,
                        'credit': checkout_amount,
                        'debit': 0.0,
                        'currency_id': cur.id,
                        'amount_currency': -checkout_amount,
                    }))

                    inter_com_entry1 = self.env['account.move'].sudo().with_context(default_company_id=company.id).with_company(company).create({
                        'move_type': 'entry',
                        'is_ygg_entry': True,
                        'ref': i.title + "[Intercompany Entries based on owner entity of the retailer in "+company.name+"]",
                        'journal_id': company.sudo().inter_company_journal_id.sudo().id,
                        'date': i.created_on.date(),
                        'company_id': company.id,
                        'line_ids': int_vals1,
                    })
                    i.move_ids |= inter_com_entry1.sudo()

            entry_3['line_ids'] = entry_list_3
            entry_5['line_ids'] = entry_list_5
            if entry_3['line_ids']:
                entry_3 = self.env['account.move'].sudo().create(entry_3)
                i.move_ids |= entry_3
            if entry_5['line_ids']:
                entry_5 = self.env['account.move'].sudo().create(entry_5)
                i.move_ids |= entry_5
            i.create_picking()
            i.return_picking_id = False
            i.is_journal_created = True

    def action_post_entries(self):
        ygg_so = self.env['group.gift.orders'].browse(self.env.context['active_ids'])
        for rec in ygg_so:
            move_ids = rec.sudo().move_ids.sudo().ids
            line_moves = rec.order_line.mapped('move_id').ids + rec.order_line.sudo().mapped('sale_entry_id').ids
            moves = move_ids + line_moves
            move_ids = self.env['account.move'].browse(moves)
            move_ids.filtered(lambda x: x.state not in ('posted', 'cancel')).action_post()
            rec.compute_company()

    def action_view_journal_entries(self):
        move_ids = self.sudo().move_ids.sudo().ids
        line_moves = self.order_line.sudo().mapped('sale_entry_id').ids
        moves = move_ids + line_moves
        tree_id = self.env.ref('kg_ygg_database.view_ygg_invoice_tree').id
        form_id = self.env.ref('account.view_move_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', moves)],
            'context': "{'create': False}",
            'views': [(tree_id, 'tree'), (form_id, 'form')],
        }
