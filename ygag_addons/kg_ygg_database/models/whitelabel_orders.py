import json
from datetime import date
import psycopg2

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class WhiteLabelOrder(models.Model):
    _name = 'white.label.order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'White Label Orders'
    _order = 'id desc'
    _rec_name = 'ygg_record_id'

    name = fields.Char("Name", default="New", required=True, readonly=True)
    ygg_record_id = fields.Integer("Order ID", copy=False)
    db_name = fields.Char("Database name")

    state = fields.Selection(
        [("pending", "Pending"), ("awaiting_fulfillment", "Awaiting Fulfillment"),
         ("awaiting_payment", "Awaiting Payment"), ("cancelled", "Cancelled"),
         ("entry_created", "Entry Created"), ("entry_posted", "Entry Posted")], default='awaiting_fulfillment',
        string='Status', copy=False)
    sold_on = fields.Datetime('Sold On')
    date_created = fields.Datetime('Date Added')
    customer_id = fields.Integer('Customer')
    customer_name = fields.Char('Customer Name')
    customer_email = fields.Char('Customer Email')
    customer_phone = fields.Char('Customer Phone')
    amount_total = fields.Monetary('Total', compute="compute_total_amount")
    amount_tax = fields.Monetary('Total Tax', compute="compute_total_amount")
    amount_handling_fee = fields.Monetary('Total Handling Fee')
    amount_gateway_charge = fields.Monetary('Total Gateway Charge', compute="compute_total_amount")
    total_all_amount = fields.Monetary('Total', compute="compute_total_amount")
    move_ids = fields.Many2many('account.move', copy=False)
    order_items = fields.One2many('white.label.order.item', 'order_id', ondelete='cascade')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    payment_generated = fields.Boolean('Payment Generated', copy=False)
    order_status = fields.Selection([('unaccounted', 'Unaccounted'),
                                     ('draft', 'Draft'),
                                     ('partial', 'Partially Accounted'),
                                     ('accounted', 'Accounted'),
                                     ('paid', 'Paid')],
                                    string='Order Status', default='unaccounted')

    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    return_picking_id = fields.Many2one("stock.picking", string="Return Picking", copy=False)

    check_order_status = fields.Boolean(compute="compute_order_status")
    partner_id = fields.Many2one('res.partner', string='Customer')
    company_id = fields.Many2one(
        string='Company',
        comodel_name='res.company',
        store=True
        )
    gift_value_aed = fields.Float('Gift Value (AED)',
                                  compute="compute_total_amount")

    @api.onchange('move_ids')
    @api.depends('move_ids')
    def compute_order_status(self):
        for rec in self:
            rec.check_order_status = True
            if rec.payment_generated and all(m.state in ['posted', 'cancel'] for m in rec.move_ids):
                rec.write({'order_status': 'paid'})
            elif not rec.move_ids or (all(m.state == 'cancel' for m in rec.move_ids) and rec.move_ids):
                rec.write({'order_status': 'unaccounted'})
            elif all(m.state in ['draft', 'cancel'] for m in rec.move_ids) and rec.move_ids:
                rec.write({'order_status': 'draft'})
            elif all(m.state in ['posted', 'cancel'] for m in rec.move_ids) and rec.move_ids:
                rec.write({'order_status': 'accounted',
                           'state': 'entry_posted'})
            else:
                rec.write({'order_status': 'partial'})

    def action_view_ret_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.picking_id.sudo().id
        return action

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
                'origin': rec.name,
                'immediate_transfer': False,
                'company_id': out_pick.company_id.id,

            })
            for line in rec.order_items:
                self.env['stock.move'].sudo().create({
                    'name': line.brand_id.name,
                    'product_id': line.brand_id.id,
                    'product_uom_qty': line.qty,
                    'quantity_done': line.qty,
                    'picking_id': out_picking.id,
                    'picking_type_id': out_pick.sudo().id,
                    'location_id': out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()
            rec.picking_id = out_picking.id
            rec.return_picking_id = False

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
            for line in rec.order_items:
                self.env['stock.move'].sudo().create({
                    'name': line.brand_id.name,
                    'product_id': line.brand_id.id,
                    'product_uom_qty': line.qty,
                    'quantity_done': line.qty,
                    'picking_id': out_picking.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()
            rec.return_picking_id = out_picking.id

    def action_post_entries(self):
        white_orders = self.env['white.label.order'].browse(self.env.context['active_ids']).filtered(lambda x: x.state == 'entry_created')
        for rec in white_orders:
            rec.move_ids.action_post()
            rec.state = 'entry_posted'

    def action_update_reference(self):
        white_orders = self.env['white.label.order'].browse(self.env.context['active_ids'])
        order_lines = white_orders.order_items.filtered(lambda x: x.payment_code in ['ADCBTP', 'ADCBTPC'])
        if not order_lines:
            raise UserError("There are no order items with ADCB Touchpoints!")
        database = self.env['ygg.config'].search([('db_name', '=', 'ygag_b2c_payback_db')], limit=1)
        if database:
            con = psycopg2.connect(
                host=database.url,
                user=database.login,
                password=database.password,
                database=database.db_name,
                port=database.port_no
            )
            cur = con.cursor()
            for line in order_lines:
                if line.inv_id:
                    my_query = "SELECT reference_id FROM integrations_purchaserequest WHERE invoice = '" + str(line.inv_id) + "' AND (payment_status = true OR redemption_status = true)"
                    cur.execute(my_query)
                    columns = [column[0] for column in cur.description]
                    references = []
                    for row in cur.fetchall():
                        references.append(dict(zip(columns, row)))
                    if references:
                        line.payment_reference = references[0]['reference_id']

    def action_cron_update_reference(self):
        white_orders = self.env['white.label.order'].sudo().search([('state', '=', 'awaiting_fulfillment')])
        order_lines = white_orders.order_items.filtered(lambda x: x.payment_code in ['ADCBTP', 'ADCBTPC'])
        if order_lines:
            database = self.env['ygg.config'].search([('db_name', '=', 'ygag_b2c_payback_db')], limit=1)
            if database:
                con = psycopg2.connect(
                    host=database.url,
                    user=database.login,
                    password=database.password,
                    database=database.db_name,
                    port=database.port_no
                )
                cur = con.cursor()
                for line in order_lines:
                    if line.inv_id:
                        my_query = "SELECT reference_id FROM integrations_purchaserequest WHERE invoice = '" + str(line.inv_id) + "' AND (payment_status = true OR redemption_status = true)"
                        cur.execute(my_query)
                        columns = [column[0] for column in cur.description]
                        references = []
                        for row in cur.fetchall():
                            references.append(dict(zip(columns, row)))
                        if references:
                            line.payment_reference = references[0]['reference_id']

    @api.depends('order_items', 'order_items.amount', 'order_items.currency_id', 'order_items.gift_value_aed')
    def compute_total_amount(self):
        for rec in self:
            tot_amount = 0
            tot_vat_amount = 0
            tot_gateway_charge = 0
            tot_handling_fee = 0
            rec.gift_value_aed = 0
            for line in rec.order_items:
                rec.gift_value_aed += line.gift_value_aed
                if rec.currency_id != line.currency_id and rec.company_id:
                    tot_amount += line.currency_id._convert(line.amount, rec.currency_id, rec.company_id, rec.date_created.date() or date.today())
                    tot_vat_amount += line.currency_id._convert(line.vat_amount, rec.currency_id, rec.company_id, rec.date_created.date() or date.today())
                    tot_gateway_charge += line.currency_id._convert(line.gateway_charge, rec.currency_id, rec.company_id, rec.date_created.date() or date.today())
                    tot_handling_fee += line.currency_id._convert(line.handling_fee, rec.currency_id, rec.company_id, rec.date_created.date() or date.today())
                else:
                    tot_amount += line.amount
                    tot_vat_amount += line.vat_amount
                    tot_gateway_charge += line.gateway_charge
                    tot_handling_fee += line.handling_fee
            rec.amount_total = tot_amount
            rec.amount_tax = tot_vat_amount
            rec.amount_gateway_charge = tot_gateway_charge
            rec.amount_handling_fee = tot_handling_fee
            rec.total_all_amount = tot_amount + tot_vat_amount + tot_gateway_charge + tot_handling_fee

    @api.model
    def create(self, values):
        values['name'] = self.env['ir.sequence'].next_by_code('white.label.order') or _('New')
        result = super(WhiteLabelOrder, self).create(values)
        return result

    def action_reset(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.create_return()
        self.write({
            'state': 'pending',
            'move_ids': False,
            'payment_generated': False,
        })

    def action_create_entry(self):
        if self.env.context.get('active_ids'):
            orders = self.env['white.label.order'].browse(self.env.context['active_ids']).filtered(lambda x: x.state != 'entry_created')
        else:
            orders = self

        for i in orders:
            if i.move_ids and any(x.state != 'cancel' for x in i.move_ids):
                raise UserError(_("Already created an entry!"))
            deferred_receivable = self.env.company.white_deferred_receivable_id.id
            deferred_journal_id = self.env.company.white_deferred_journal_id.id
            sales_journal_id = self.env.company.white_sales_journal_id.id
            revenue_processing_fee_ac_id = self.env.company.white_revenue_processing_fee_account_id.id
            white_label_sale_acc_id = self.env.company.white_label_sale_acc_id.id
            white_cost_sale_acc_id = self.env.company.white_cost_sale_acc_id.id
            white_vat_out_ac_id = self.env.company.white_vat_output_acc_id.id
            payment_methods = i.order_items.mapped('payment_method_id')
            cost_val = []
            retailers = list(set(i.order_items.mapped('retailer_id')))
            for ret in retailers:
                ret_lines = i.order_items.filtered(lambda x: x.retailer_id.id == ret.id)
                redeemed_amount = sum(ret_lines.mapped('redeemed_amount'))
                paid_amount = sum(ret_lines.mapped('paid_amount'))
                gateway_charge = sum(ret_lines.mapped('gateway_charge'))
                vat_amount = sum(ret_lines.mapped('vat_amount'))
                currency = ret.base_currency_id

                com_redeemed_amount = redeemed_amount
                if redeemed_amount:
                    com_redeemed_amount = currency._convert(redeemed_amount, self.env.company.currency_id,
                                                            self.env.company, i.date_created.date())

                com_paid_amount = paid_amount
                if paid_amount:
                    com_paid_amount = currency._convert(paid_amount, self.env.company.currency_id, self.env.company,
                                                        i.date_created.date())

                com_gateway_charge = gateway_charge
                if gateway_charge:
                    com_gateway_charge = currency._convert(gateway_charge, self.env.company.currency_id, self.env.company,
                                                         i.date_created.date())

                com_vat_amount = vat_amount
                if vat_amount:
                    com_vat_amount = currency._convert(vat_amount, self.env.company.currency_id, self.env.company,
                                                       i.date_created.date())

                cost_val.append((0, 0, {
                    'name': 'Control Vendor',
                    'partner_id': ret.id,
                    'account_id': ret.get_currency_account('clearing'),
                    'credit': (com_redeemed_amount + com_paid_amount) - (com_vat_amount + com_gateway_charge),
                    'debit': 0.0,
                    'currency_id': i.currency_id.id,
                    'amount_currency': -1 * ((redeemed_amount + paid_amount) - (vat_amount + gateway_charge)),
                }))

            deff_vals = []
            sale_vals = []

            for pay in list(set(payment_methods)):
                pay_lines = i.order_items.filtered(lambda x: x.payment_method_id.id == pay.id)
                redeemed_amount = sum(pay_lines.mapped('redeemed_amount'))
                paid_amount = sum(pay_lines.mapped('paid_amount'))
                gateway_charge = sum(pay_lines.mapped('gateway_charge'))
                vat_amount = sum(pay_lines.mapped('vat_amount'))
                currency = pay.currency_id

                com_redeemed_amount = redeemed_amount
                if redeemed_amount:
                    com_redeemed_amount = currency._convert(redeemed_amount, self.env.company.currency_id, self.env.company, i.date_created.date())

                com_paid_amount = paid_amount
                if paid_amount:
                    com_paid_amount = currency._convert(paid_amount, self.env.company.currency_id, self.env.company, i.date_created.date())

                com_gateway_charge = gateway_charge
                if gateway_charge:
                    com_gateway_charge = currency._convert(gateway_charge, self.env.company.currency_id, self.env.company, i.date_created.date())

                com_vat_amount = vat_amount
                if vat_amount:
                    com_vat_amount = currency._convert(vat_amount, self.env.company.currency_id, self.env.company, i.date_created.date())

                # Recording of receivable on the basis of payment report
                if redeemed_amount:
                    deff_vals.append((0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': pay.points_partner_id.white_checkout_account_id.id,
                        'partner_id': pay.points_partner_id.id,
                        'debit': com_redeemed_amount,
                        'credit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': redeemed_amount,
                    }))

                if paid_amount:
                    deff_vals.append((0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': pay.partner_id.white_checkout_account_id.id,
                        'partner_id': pay.partner_id.id,
                        'debit': com_paid_amount,
                        'credit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': paid_amount,
                    }))
                deff_vals.append((0, 0, {
                    'name': 'Deferred Receivable',
                    'account_id': deferred_receivable,
                    'credit': com_redeemed_amount + com_paid_amount,
                    'debit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': -1 * (redeemed_amount + paid_amount),
                }))

                # Recording of Sales
                if redeemed_amount:
                    sale_vals.append((0, 0, {
                        'name': 'Advance from Checkout - White Label Gift',
                        'account_id': pay.points_partner_id.white_label_adv_acc_id.id,
                        'partner_id': pay.points_partner_id.id,
                        'debit': com_redeemed_amount,
                        'credit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': redeemed_amount,
                    }))
                if paid_amount:
                    sale_vals.append((0, 0, {
                        'name': 'Advance from Checkout - White Label Gift',
                        'account_id': pay.partner_id.white_label_adv_acc_id.id,
                        'partner_id': pay.partner_id.id,
                        'debit': com_paid_amount,
                        'credit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': paid_amount,
                    }))
                if gateway_charge:
                    sale_vals.append((0, 0, {
                        'name': 'Revenue - Handling Fee',
                        'account_id': revenue_processing_fee_ac_id,
                        'credit': com_gateway_charge,
                        'debit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': -1 * gateway_charge,
                    }))

                if vat_amount:
                    sale_vals.append((0, 0, {
                        'name': 'VAT Output',
                        'account_id': white_vat_out_ac_id,
                        'credit': com_vat_amount,
                        'debit': 0.0,
                        'currency_id': currency.id,
                        'amount_currency': -1 * vat_amount,
                    }))
                sale_vals.append((0, 0, {
                    'name': 'White Label Gift Sale',
                    'account_id': white_label_sale_acc_id,
                    'credit': (com_redeemed_amount + com_paid_amount) - (com_vat_amount + com_gateway_charge),
                    'debit': 0.0,
                    'currency_id': currency.id,
                    'amount_currency': -1 * ((redeemed_amount + paid_amount) - (vat_amount + gateway_charge)),
                }))


                # Recording of Cost

                cost_val.append((0, 0, {
                    'name': 'White Label-Cost of Sale',
                    'account_id': white_cost_sale_acc_id,
                    'credit': 0.0,
                    'debit': (com_redeemed_amount + com_paid_amount) - (com_vat_amount + com_gateway_charge),
                    'currency_id': i.currency_id.id,
                    'amount_currency': (redeemed_amount + paid_amount) - (vat_amount + gateway_charge),
                }))

            deff_move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': i.name + "[Recording of receivable on the basis of payment report]",
                'journal_id': deferred_journal_id,
                'date': i.date_created.date(),
                'line_ids': deff_vals,
            })
            i.move_ids |= deff_move

            sale_move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ref': i.name + "[Recording of sales]",
                'journal_id': int(sales_journal_id),
                'date': i.date_created.date(),
                'line_ids': sale_vals
            })

            i.move_ids |= sale_move

            cost_move = self.env['account.move'].create({
                'move_type': 'entry',
                # 'is_ygg_entry': True,
                'ref': i.name + "[Recording of Cost]",
                'journal_id': int(sales_journal_id),
                'date': i.date_created.date(),
                'line_ids': cost_val
            })
            i.move_ids |= cost_move

            i.create_picking()
            i.return_picking_id = False
            i.state = 'entry_created'


    # def action_create_entry(self):
    #     for i in self:
    #         total_amount = i.amount_total
    #         total_gateway_charge = i.amount_gateway_charge
    #         tot_vat_amount = i.amount_tax
    #         deferred_receivable = self.env.company.white_deferred_receivable_id.id
    #         deferred_journal_id = self.env.company.white_deferred_journal_id.id
    #         sales_journal_id = self.env.company.white_sales_journal_id.id
    #         revenue_processing_fee_ac_id = self.env.company.white_revenue_processing_fee_account_id.id
    #         white_label_sale_acc_id = self.env.company.white_label_sale_acc_id.id
    #         white_cost_sale_acc_id = self.env.company.white_cost_sale_acc_id.id
    #         white_vat_out_ac_id = self.env.company.white_vat_output_acc_id.id
    #         white_checkout_account_id = self.env.company.white_checkout_account_id.id
    #
    #         # Recording of receivable on the basis of payment report
    #         deff_vals = []
    #         deff_vals.append((0, 0, {
    #             'name': 'Receivable from Checkout',
    #             'account_id': white_checkout_account_id,
    #             'debit': total_amount,
    #             'credit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': total_amount,
    #         }))
    #         deff_vals.append((0, 0, {
    #             'name': 'Deferred Receivable',
    #             'account_id': deferred_receivable,
    #             'credit': total_amount,
    #             'debit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': -1 * total_amount,
    #         }))
    #
    #         deff_move = self.env['account.move'].create({
    #             'move_type': 'entry',
    #             'is_ygg_entry': True,
    #             'ref': i.name + "[Recording of receivable on the basis of payment report]",
    #             'journal_id': deferred_journal_id,
    #             'date': i.date_created.date(),
    #             'line_ids': deff_vals,
    #         })
    #         i.move_ids |= deff_move
    #
    #         # Recording of Sales
    #
    #         sale_vals = []
    #
    #         sale_vals.append((0, 0, {
    #             'name': 'Advance from Checkout - White Label Gift',
    #             'account_id': white_label_adv_acc_id,
    #             'debit': total_amount,
    #             'credit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': total_amount,
    #         }))
    #
    #         sale_vals.append((0, 0, {
    #             'name': 'Revenue - Handling Fee',
    #             'account_id': revenue_processing_fee_ac_id,
    #             'credit': total_gateway_charge,
    #             'debit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': -1 * total_gateway_charge,
    #         }))
    #
    #         sale_vals.append((0, 0, {
    #             'name': 'VAT Output',
    #             'account_id': white_vat_out_ac_id,
    #             'credit': tot_vat_amount,
    #             'debit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': -1 * tot_vat_amount,
    #         }))
    #         sale_vals.append((0, 0, {
    #             'name': 'White Label Gift Sale',
    #             'account_id': white_label_sale_acc_id,
    #             'credit': total_amount - (tot_vat_amount + total_gateway_charge),
    #             'debit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': -1 * (total_amount - (tot_vat_amount + total_gateway_charge)),
    #         }))
    #
    #         # entry4
    #         sale_move = self.env['account.move'].create({
    #             'move_type': 'entry',
    #             'is_ygg_entry': True,
    #             'ref': i.name + "[Recording of sales]",
    #             'journal_id': int(sales_journal_id),
    #             'date': i.date_created.date(),
    #             'line_ids': sale_vals
    #         })
    #
    #         i.move_ids |= sale_move
    #
    #         # Recording of Cost
    #         cost_val = []
    #
    #         cost_val.append((0, 0, {
    #             'name': 'White Label-Cost of Sale',
    #             'account_id': white_cost_sale_acc_id,
    #             'credit': 0.0,
    #             'debit': total_amount - (tot_vat_amount + total_gateway_charge),
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': total_amount - (tot_vat_amount + total_gateway_charge),
    #
    #         }))
    #         cost_val.append((0, 0, {
    #             'name': 'Control Vendor',
    #             'account_id': i.currency_id.payable_clearing_acc_id.id,
    #             'credit': total_amount - (tot_vat_amount + total_gateway_charge),
    #             'debit': 0.0,
    #             'currency_id': i.currency_id.id,
    #             'amount_currency': -1 * (total_amount - (tot_vat_amount + total_gateway_charge)),
    #         }))
    #
    #         cost_move = self.env['account.move'].create({
    #             'move_type': 'entry',
    #             'is_ygg_entry': True,
    #             'ref': i.name + "[Recording of Cost]",
    #             'journal_id': int(sales_journal_id),
    #             'date': i.date_created.date(),
    #             'line_ids': cost_val
    #         })
    #         i.move_ids |= cost_move
    #
    #         i.state = 'entry_created'

    def view_entry(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entry',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.move_ids.ids)],
            'res_model': 'account.move',
            'context': "{'create': False}"
        }


class WhiteLabelOrderItem(models.Model):
    _name = 'white.label.order.item'

    order_id = fields.Many2one('white.label.order', string="Order ID")
    ygg_record_id = fields.Integer("Order ID", copy=False)
    db_name = fields.Char("Database name")
    object_id = fields.Integer(string="Object ID")
    qty = fields.Integer(string="Qty")
    date_added = fields.Datetime(string="Date Added")
    amount = fields.Monetary(string="Amount")
    vat_amount = fields.Monetary(string="VAT Amount")
    handling_fee = fields.Monetary(string="Handling Fee")
    currency_id = fields.Many2one('res.currency', string="Currency")
    payment_currency = fields.Char(string="Payment Currency")
    payment_currency_id = fields.Many2one('res.currency', string="Payment Currency ID")
    payment_method = fields.Char(string="Payment Method")
    payment_method_id = fields.Many2one('payment.gateway.method', string="Payment Method ID", compute="_compute_payment_method")
    gateway_charge = fields.Monetary(string="Gateway Charge")
    redeemed_amount = fields.Monetary(string="Redeemed Amount")
    paid_amount = fields.Monetary(string="Paid Amount")
    payment_code = fields.Char(string="Payment Code")
    payment_reference = fields.Char(string="Payment Reference")
    settlement_id = fields.Char("Settlement ID", compute="compute_settlement_id")
    inv_id = fields.Integer(string="Invoice ID")
    brand_id = fields.Many2one('product.product', string="Brand")
    retailer_id = fields.Many2one(related="brand_id.retailer_id", string="Retailer")
    sold_on = fields.Datetime('Sold On')
    redeemed_date = fields.Datetime('Redeemed On')
    fulfillment_date = fields.Datetime('Fulfilled On')
    cancelled_date = fields.Datetime('Cancelled On')
    expiry_date = fields.Datetime('Expiry Date')
    gift_value_aed = fields.Float("Gift Value AED")
    commission_rate = fields.Char("Commission Rate")
    settlement_currency_id = fields.Many2one(
        related="brand_id.retailer_id.base_currency_id"
    )
    exchange_rate = fields.Float(
        string="FX Rate",
        compute="_compute_settlement_amount",
    )
    amount_in_settlement_currency = fields.Monetary(
        string="Amount (Settlement Currency)",
        currency_field="settlement_currency_id",
        compute="_compute_settlement_amount",
    )

    @api.depends("amount_in_settlement_currency")
    def _compute_settlement_amount(self):
        for record in self:
            fx_rate = self.env["ygg.exchange.rate"].get_ygg_exchange_rate(
                from_currency=record.currency_id.id,
                to_currency=record.settlement_currency_id.id
            )
            record.amount_in_settlement_currency = record.amount * fx_rate
            record.exchange_rate = fx_rate

    @api.onchange('payment_reference')
    def compute_settlement_id(self):
        for rec in self:
            rec.settlement_id = ''
            pg_import = self.env['pg.import'].search([('payment_reference', '=', rec.payment_reference)])
            if pg_import:
                rec.gateway_charge = sum(pg_import.mapped('gateway_charge')) if not rec.gateway_charge else rec.gateway_charge
                rec.vat_amount = sum(pg_import.mapped('vat_amount')) if not rec.vat_amount else rec.vat_amount
                rec.settlement_id = pg_import[0].settlement_id

    # @api.depends('payment_currency')
    # def _compute_payment_currency(self):
    #     for rec in self:
    #         currency = self.env['res.currency'].search([('name', '=', rec.payment_currency)])
    #         rec.payment_currency_id = currency.id

    @api.depends('payment_method', 'currency_id')
    def _compute_payment_method(self):
        for rec in self:
            pay_method = self.env['payment.gateway.method'].search([('name', '=', rec.payment_method),
                                                                    ('currency_id', '=', rec.currency_id.id)])
            if not pay_method:
                pay_method = self.env['payment.gateway.method'].create({
                    'name': rec.payment_method,
                    'currency_id': rec.currency_id.id,
                })
            rec.payment_method_id = pay_method.id
