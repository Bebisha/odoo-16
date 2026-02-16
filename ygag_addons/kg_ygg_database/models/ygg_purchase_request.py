from datetime import datetime, date

from odoo import api, fields, models, tools, _
from odoo.exceptions import UserError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class YggPurchaseRequest(models.Model):
    _name = 'ygg.purchase.request'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin', 'approval.template']
    _order = 'id desc'
    _description = 'Purchase Request'

    name = fields.Char(string='Name', required=True, default='New', copy=False)
    partner_id = fields.Many2one('res.partner', string="Merchant", required=True, readonly=True, domain="[('api_preset', '=', 'preset'), ('supplier_rank', '>', 0)]",
                             states={"draft": [("readonly", "=", False)]})
    request_date = fields.Date(default=fields.Date.context_today, readonly=True,
                             states={"draft": [("readonly", "=", False)]})
    received_date = fields.Date(default=fields.Date.context_today)
    purchase_currency_id = fields.Many2one('res.currency', string="Currency", required=True)
    ygg_po_line_ids = fields.One2many('ygg.purchase.line', 'ygg_po_id')
    state = fields.Selection(
        selection=[('draft', "Draft"), ('waiting', 'Waiting for Approval'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('bill', 'Bill Created'), ('received', 'Received'), ('cancel', "Cancelled")],
        string="State", help='Status', readonly=True, copy=False, index=True, tracking=True, default='draft')
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    move_ids = fields.Many2many('account.move', string='Journal Entry', copy=False)
    picking_id = fields.Many2one("stock.picking", string="Picking", copy=False)
    return_picking_id = fields.Many2one("stock.picking", string="Return Picking", copy=False)
    amount_total = fields.Monetary(string='Total Amount', compute='compute_total', currency_field='purchase_currency_id')
    amount_tax = fields.Monetary(string="Total Vat", compute="compute_total", currency_field='purchase_currency_id')
    commission_amount = fields.Monetary(string="Total Commission", compute="compute_total", currency_field='purchase_currency_id')

    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_approver = fields.Boolean(compute='compute_is_approver')

    def compute_is_approver(self):
        for rec in self:
            rec.is_approver = rec.show_approval_buttons()

    @api.depends('ygg_po_line_ids.qty', 'ygg_po_line_ids.price_unit', 'ygg_po_line_ids.tax_id')
    def compute_total(self):
        for rec in self:
            rec.amount_total = sum(rec.ygg_po_line_ids.mapped('sub_total'))
            total_tax = 0
            for line in rec.ygg_po_line_ids:
                total_tax += line.sub_total * (line.tax_id.amount / 100)
            rec.amount_tax = total_tax
            rec.commission_amount = sum(rec.ygg_po_line_ids.mapped('commission_amount'))

    def action_view_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.picking_id.sudo().id
        return action

    def action_view_ret_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.return_picking_id.sudo().id
        return action

    def create_picking(self):
        for rec in self:
            in_pick = self.env['stock.picking.type'].sudo().search(
                [('code', '=', 'incoming'), ('company_id', '=', self.env.company.id)], limit=1)
            in_picking = self.env['stock.picking'].sudo().create({
                'location_id': in_pick.sudo().default_location_src_id.id,
                'location_dest_id': in_pick.sudo().default_location_dest_id.id,
                'picking_type_id': in_pick.sudo().id,
                'partner_id': rec.partner_id.id,
                'origin': rec.name,
                'scheduled_date': rec.received_date,
                'immediate_transfer': False,
                'company_id': in_pick.company_id.id,
            })

            for line in rec.ygg_po_line_ids:
                self.env['stock.move'].sudo().create({
                    'name': line.product_id.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.qty,
                    'quantity_done': line.qty,
                    'picking_id': in_picking.id,
                    'picking_type_id': in_pick.sudo().id,
                    'date': rec.received_date,
                    'location_id': in_pick.sudo().default_location_src_id.id,
                    'location_dest_id': in_pick.sudo().default_location_dest_id.id,
                })
            in_picking.action_confirm()
            in_picking.button_validate()
            rec.picking_id = in_picking.id

    def create_return(self):
        for rec in self:
            if rec.picking_id:
                ret_out_pick = self.env['stock.picking.type'].sudo().search(
                    [('code', '=', 'incoming'), ('company_id', '=', self.env.company.id)], limit=1).return_picking_type_id
                ret_picking = self.env['stock.picking'].sudo().create({
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'origin': 'Return of ' + rec.picking_id.name,
                    'partner_id': rec.partner_id.id,
                    'immediate_transfer': False,
                    'company_id': ret_out_pick.company_id.id,

                })
                for line in rec.ygg_po_line_ids:
                    self.env['stock.move'].sudo().create({
                        'name': line.product_id.name,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.qty,
                        'quantity_done': line.qty,
                        'picking_id': ret_picking.id,
                        'picking_type_id': ret_out_pick.sudo().id,
                        'location_id': ret_out_pick.sudo().default_location_src_id.id,
                        'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                    })
                ret_picking.action_confirm()
                ret_picking.button_validate()

                rec.return_picking_id = ret_picking.id

    def request(self):
        self.write({"state": 'waiting'})
        self.return_picking_id = False
        self.picking_id = False
        return super(YggPurchaseRequest, self).request()

    def approve(self):
        res = super(YggPurchaseRequest, self).approve()
        if self.approval_state == 'approve':
            self.state = 'approved'
        return res

    def reject(self):
        res = super(YggPurchaseRequest, self).reject()
        if self.approval_state == 'reject':
            self.move_ids.button_draft()
            self.move_ids.button_cancel()
            if self.picking_id.state == 'done':
                self.create_return()
            self.state = 'rejected'
        return res
    # def action_send_approval(self):
    #     div_head_users = self.env.ref('account.group_account_manager').users
    #     for usr in div_head_users:
    #         self.activity_schedule('kg_ygg_database.finance_approval_type',
    #                            user_id=usr.id,
    #                            note=f'The user {self.env.user.name} requested to approve the Purchase Request {self.name}. Please Verify and approve the purchase request.')
    #     self.write({"state": 'waiting'})
    #     self.return_picking_id = False
    #     self.picking_id = False

    def action_approve(self):
        finance_activity_type = self.env.ref('kg_ygg_database.finance_approval_type')
        finance_activity = self.activity_ids.filtered(
            lambda l: l.activity_type_id == finance_activity_type)
        finance_activity.unlink()
        self.state = 'approved'

    def action_reject(self):
        finance_activity_type = self.env.ref('kg_ygg_database.finance_approval_type')
        finance_activity = self.activity_ids.filtered(
            lambda l: l.activity_type_id == finance_activity_type)
        finance_activity.unlink()
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        if self.picking_id.state == 'done':
            self.create_return()
        self.state = 'rejected'

    @api.depends('ygg_po_line_ids.sub_total')
    def _compute_total(self):
        self.amount_total = 0
        for rec in self:
            rec.amount_total = sum(rec.ygg_po_line_ids.mapped('sub_total'))

    def view_bills(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accounting Entry',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.move_ids.ids)],
            'res_model': 'account.move',
            'context': "{'create': False}"
        }

    @api.onchange('partner_id')
    def onchange_merchant_id(self):
        self.purchase_currency_id = self.partner_id.base_currency_id.id

    @api.model
    def create(self, values):
        if values.get('name', 'New') == 'New':
            values['name'] = self.env['ir.sequence'].next_by_code('ygg.purchase.request') or '/'
        return super(YggPurchaseRequest, self).create(values)

    def action_bill(self):
        vals = []
        amount = self.amount_total
        tax_amount = self.amount_tax
        commission_amount = self.commission_amount
        if self.env.company.currency_id.id != self.purchase_currency_id.id:
            amount = self.purchase_currency_id._convert(
                self.amount_total, self.env.company.currency_id, self.env.company, date.today())
            tax_amount = self.purchase_currency_id._convert(
                self.amount_tax, self.env.company.currency_id, self.env.company, date.today())
            commission_amount = self.purchase_currency_id._convert(
                self.commission_amount, self.env.company.currency_id, self.env.company, date.today())

        if not self.partner_id.customer_type:
            raise UserError(
                _("Missing customer type!"))

        if not self.partner_id.api_preset:
            raise UserError(
                _("Missing customer type (API/PRESET)!"))

        if not self.partner_id.corporate_region_id:
            raise UserError(
                _("Missing region in merchant!"))

        if not self.partner_id.get_currency_account('payable'):
            raise UserError("No payable account in merchant base currency!")

        if self.partner_id.customer_type not in ['post_paid', 'pre_paid']:
            raise UserError(
                _("Merchant type should be Postpaid/Prepaid!"))

        if self.partner_id.api_preset != 'preset':
            raise UserError(
                _("Merchant should be Postpaid/Prepaid Preset merchant!"))

        if not self.env.company.unrealised_comm_acc_id and not self.partner_id.unrealised_comm_acc_id:
            raise UserError(
                _("Unrealized account is not set!"))

        if not self.env.company.inventory_stock_acc_id:
            raise UserError(
                _("Inventory Stock account is not set!"))

        if self.partner_id.customer_type == 'post_paid' and not self.env.company.inventory_payable_acc_id:
            raise UserError(
                _("Inventory Payable account is not set!"))

        if self.partner_id.customer_type == 'pre_paid' and not self.env.company.inventory_transit_acc_id:
            raise UserError(
                _("Inventory In-Transit account is not set!"))

        purchase_journal = self.env['account.journal'].search([('type', '=', 'purchase')], limit=1)

        if self.partner_id.customer_type == 'post_paid' and self.partner_id.api_preset == 'preset':
            if self.partner_id.add_commission:
                total_base_amount = amount + commission_amount
                total_amount = self.amount_total + self.commission_amount
            else:
                total_base_amount = amount
                total_amount = self.amount_total
            vals.append((0, 0, {
                'name': 'Inventory Stocks',
                'account_id': self.env.company.inventory_stock_acc_id.id,
                'partner_id': self.partner_id.id,
                'debit': total_base_amount,
                'credit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': total_amount,
            }))

            vat_account = self.ygg_po_line_ids.mapped('tax_id').mapped('invoice_repartition_line_ids').mapped('account_id')[
                0].id if self.ygg_po_line_ids.mapped('tax_id') else False

            if tax_amount:
                vals.append((0, 0, {
                    'name': 'VAT Payable',
                    'partner_id': self.partner_id.id,
                    'account_id': vat_account,
                    'currency_id': self.purchase_currency_id.id,
                    'debit': 0.0,
                    'credit': tax_amount,
                    'amount_currency': -1 * self.amount_tax,
                }))

            if commission_amount:
                vals.append((0, 0, {
                    'name': 'Unrealized Commission',
                    'partner_id': self.partner_id.id,
                    'account_id': self.partner_id.unrealised_comm_acc_id.id if self.partner_id.unrealised_comm_acc_id else self.env.company.unrealised_comm_acc_id.id,
                    'currency_id': self.purchase_currency_id.id,
                    'debit': 0.0,
                    'credit': commission_amount,
                    'amount_currency': -1 * self.commission_amount,
                }))

            vals.append((0, 0, {
                'name': 'Inventory Accounts Payable',
                'account_id': self.env.company.inventory_payable_acc_id.id,
                'partner_id': self.partner_id.id,
                'credit': total_base_amount - (tax_amount + commission_amount),
                'debit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': -1 * (total_amount - (self.amount_tax + self.commission_amount)),
            }))
            move = self.env['account.move'].create({
                'ref': 'Raise a request for preset codes with merchant/retailer through PO',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'journal_id': purchase_journal.id,
                'ygg_purchase_req_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })
            self.move_ids |= move
            self.create_picking()
            self.state = 'received'
        elif self.partner_id.customer_type == 'pre_paid' and self.partner_id.api_preset == 'preset':
            if self.partner_id.add_commission:
                total_base_amount = amount + commission_amount
                total_amount = self.amount_total + self.commission_amount
            else:
                total_base_amount = amount
                total_amount = self.amount_total
            vals.append((0, 0, {
                'name': 'Inventory - In Transit',
                'account_id': self.env.company.inventory_transit_acc_id.id,
                'partner_id': self.partner_id.id,
                'debit': total_base_amount,
                'credit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': total_amount,
            }))

            vals.append((0, 0, {
                'name': 'Accounts Payable',
                'account_id': self.partner_id.get_currency_account('payable'),
                'partner_id': self.partner_id.id,
                'credit': total_base_amount,
                'debit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': -1 * total_amount,
            }))

            move = self.env['account.move'].create({
                'ref': 'Bill recording merchant/retailer for purchase of inventory stocks',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'is_prepaid': True,
                'journal_id': purchase_journal.id,
                'ygg_purchase_req_id': self.id,
                'date': fields.Date.today(),
                'line_ids': vals,
            })

            self.move_ids |= move
            self.state = 'bill'
        # if self.partner_id.customer_type == 'pre_paid' and self.partner_id.api_preset == 'preset':
        #     self.state = 'bill'
        else:
            self.create_picking()
            self.state = 'received'

    def action_received(self):
        for line in self.ygg_po_line_ids:
            line.qty_received = line.qty
        vals = []
        amount = self.amount_total
        if self.env.company.currency_id.id != self.purchase_currency_id.id:
            amount = self.purchase_currency_id._convert(
                self.amount_total, self.env.company.currency_id, self.env.company, date.today())

        if not self.partner_id.customer_type:
            raise UserError(
                _("Missing customer type!"))

        if not self.received_date:
            raise UserError(
                _("Please confirm received date before receiving the products!"))

        if self.partner_id.customer_type not in ['pre_paid']:
            raise UserError(
                _("Merchant type should be Prepaid!"))

        if self.partner_id.api_preset != 'preset':
            raise UserError(
                _("Merchant should be Postpaid/Prepaid Preset merchant!"))

        if not self.env.company.inventory_stock_acc_id:
            raise UserError(
                _("Inventory Stock account is not set!"))

        if self.partner_id.customer_type == 'pre_paid' and not self.env.company.inventory_transit_acc_id:
            raise UserError(
                _("Inventory In-Transit account is not set!"))

        purchase_journal = self.env['account.journal'].search([('type', '=', 'purchase')], limit=1)

        if self.partner_id.customer_type == 'pre_paid' and self.partner_id.api_preset == 'preset':
            val1 = []
            val1.append((0, 0, {
                'name': 'Inventory stocks',
                'account_id': self.env.company.inventory_stock_acc_id.id,
                'partner_id': self.partner_id.id,
                'debit': amount,
                'credit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': self.amount_total,
            }))

            val1.append((0, 0, {
                'name': 'Inventory - In Transit',
                'account_id': self.env.company.inventory_transit_acc_id.id,
                'partner_id': self.partner_id.id,
                'credit': amount,
                'debit': 0.00,
                'currency_id': self.purchase_currency_id.id,
                'amount_currency': -1 * self.amount_total,
            }))
            move1 = self.env['account.move'].create({
                'ref': 'Receipt of preset codes from merchant/retailer through PO',
                'move_type': 'entry',
                'is_ygg_entry': True,
                'journal_id': purchase_journal.id,
                'ygg_purchase_req_id': self.id,
                'date': self.received_date,
                'line_ids': val1,
            })
            self.move_ids |= move1
        self.create_picking()
        self.state = 'received'

    def action_cancel(self):
        if self.picking_id.state == 'done':
            self.create_return()
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        self.ygg_po_line_ids.write({'qty_received': 0.00})
        self.state = 'cancel'

    def action_reset(self):
        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        if self.picking_id.state == 'done':
            self.create_return()
        self.return_picking_id = False
        self.picking_id = False
        self.approval_state = False
        self.state = 'draft'


class YggPurchaseLine(models.Model):
    _name = 'ygg.purchase.line'

    ygg_po_id = fields.Many2one('ygg.purchase.request', string="Request")
    product_id = fields.Many2one('product.product', string="Product", domain="[('retailer_id', '=', partner_id)]", required=True)
    partner_id = fields.Many2one('res.partner', string="Merchant", related="ygg_po_id.partner_id")
    qty = fields.Float(string="Qty")
    price_unit = fields.Monetary(string="Price Unit")
    commission_amount = fields.Monetary(string="Commission")
    commission_per = fields.Float(string="Commission %")
    sub_total = fields.Monetary(string="Subtotal", compute="compute_sub_total")
    qty_received = fields.Float(string="Received Qty")
    currency_id = fields.Many2one(related="ygg_po_id.purchase_currency_id", string="Currency")
    state = fields.Selection(related="ygg_po_id.state", string="State")
    company_id = fields.Many2one(related="ygg_po_id.company_id", string="Company")
    request_date = fields.Date(related="ygg_po_id.request_date")
    tax_id = fields.Many2one('account.tax', domain="[('type_tax_use', '=', 'purchase')]")

    @api.onchange('qty', 'price_unit', 'commission_per')
    @api.depends('qty', 'price_unit', 'commission_per')
    def compute_sub_total(self):
        for rec in self:
            rec.sub_total = rec.qty * rec.price_unit
            rec.commission_amount = (rec.qty * rec.price_unit) * (rec.commission_per/100)
