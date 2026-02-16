from odoo import api, fields, models, exceptions
from odoo.tools import float_round


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    state = fields.Selection([
        ('draft', 'PO Requisition'),
        ('sent', 'PO Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Purchase Order'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)

    approval_level = fields.Integer(string="Approval Level", default=1,copy=False)
    approved_by_level_1 = fields.Many2one('res.users', readonly=True,copy=False)
    approved_by_level_2 = fields.Many2one('res.users', readonly=True,copy=False)
    approved_by_level_3 = fields.Many2one('res.users', readonly=True,copy=False)
    approved_by_level_4 = fields.Many2one('res.users', readonly=True,copy=False)

    approved_sign_level_1 = fields.Binary(
        string="Signature",
        related="approved_by_level_1.sign_signature",
        store=False,
        readonly=True
    )
    approved_sign_level_2 = fields.Binary(
        string="Signature",
        related="approved_by_level_2.sign_signature",
        store=False,
        readonly=True
    )
    approved_sign_level_3 = fields.Binary(
        string="Signature",
        related="approved_by_level_3.sign_signature",
        store=False,
        readonly=True
    )
    approved_sign_level_4 = fields.Binary(
        string="Signature",
        related="approved_by_level_4.sign_signature",
        store=False,
        readonly=True
    )
    dummy_placeholder = fields.Binary()

    lpo_line_item = fields.Char(string="Line Item")
    lpo_description = fields.Text(string="Description")
    lpo_net_price = fields.Float(string="Net Price (AED)")
    lpo_price_vat = fields.Float(string="Price + VAT (AED)",compute="_compute_lpo_price_vat")
    lpo_balance = fields.Float(string="Balance",compute="_compute_lpo_balance")
    lpo_budget_cost = fields.Float(string="Budgeted Cost")
    lpo_sales_price = fields.Float(string="Sales Price")
    lpo_payment_terms = fields.Char(string="Payment Terms")
    taxes_id = fields.Many2many('account.tax', string='Taxes',
                                domain=['|', ('active', '=', False), ('active', '=', True)],
                                context={'active_test': False} ,  default=lambda self: self.env['account.tax'].search([('amount', '=', 5), ('type_tax_use', '=', 'purchase')], limit=1))
    lpo_discount_value = fields.Float(string="Discount")
    lpo_discounted_price = fields.Float(string="Discounted Price")
    price = fields.Float(string="Discounted Price")
    order_amount = fields.Float(string="Order Amount")

    discount = fields.Float(string="Discount Amount", digits=(16, 2), default=0.0)
    discount_amount = fields.Float(string="Discount Amount", digits=(16, 2), default=0.0)
    discount_perc = fields.Float(string="Discount %", digits=(16, 2))
    discount_per = fields.Float(string="Discount %", digits=(16, 2))
    lpo_negotiation = fields.Float(string="Negotiation")
    negotiation_status = fields.Char(string="Negotiation Status", help="Track the current negotiation stage")
    lpo_procurement_approval = fields.Boolean(string="Procurement Approval")
    lpo_manager_approval = fields.Boolean(string="Manager Approval")
    lpo_estimation_approval = fields.Boolean(string="Estimation Approval")
    final_level_approval = fields.Boolean(string="Final Level Approval", help="Indicates if final approval is granted.")
    estimation_name = fields.Char(string="BOQ Name")
    discount_description = fields.Char(string="Description")

    procurement_comment = fields.Text(string="Procurement Dept. Comment")
    project_manager_comment = fields.Text(string="Project Manager Comment")
    estimation_comment = fields.Text(string="Estimation Dept. Comment")
    finance_comment = fields.Text(string="Finance Dept. Comment")
    remarks = fields.Text(string="Remarks & Notes")

    @api.onchange('lpo_procurement_approval')
    def _onchange_lpo_procurement_approval(self):
        if self.lpo_procurement_approval and not self.approved_by_level_1:
            self.approved_by_level_1 = self.env.user

    @api.onchange('lpo_manager_approval')
    def _onchange_lpo_manager_approval(self):
        if self.lpo_manager_approval and not self.approved_by_level_2:
            self.approved_by_level_2 = self.env.user

    @api.onchange('lpo_estimation_approval')
    def _onchange_lpo_estimation_approval(self):
        if self.lpo_estimation_approval and not self.approved_by_level_3:
            self.approved_by_level_3 = self.env.user

    @api.onchange('final_level_approval')
    def _onchange_final_level_approval(self):
        if self.final_level_approval and not self.approved_by_level_4:
            self.approved_by_level_4 = self.env.user

    def write(self, vals):
        if vals.get('lpo_procurement_approval') and not self.approved_by_level_1:
            vals['approved_by_level_1'] = self.env.user.id

        if vals.get('lpo_manager_approval') and not self.approved_by_level_2:
            vals['approved_by_level_2'] = self.env.user.id

        if vals.get('lpo_estimation_approval') and not self.approved_by_level_3:
            vals['approved_by_level_3'] = self.env.user.id

        if vals.get('final_level_approval') and not self.approved_by_level_4:
            vals['approved_by_level_4'] = self.env.user.id

        return super().write(vals)

    @api.onchange('discount_perc', 'lpo_budget_cost')
    def _onchange_discount_perc(self):
        for record in self:
            if record.discount_perc:
                record.discount_amount = record.price * (record.discount_perc / 100)
                record.lpo_budget_cost = record.price - record.discount_amount

    @api.onchange('discount_per', 'lpo_discounted_price')
    def _onchange_discount_per(self):
        for record in self:
            if record.discount_per:
                record.discount = record.price * (record.discount_per / 100)
                record.lpo_discounted_price = record.price + record.discount

    @api.onchange('discount_amount', 'lpo_budget_cost')
    def _onchange_discount_amount(self):
        for record in self:
            if record.discount_amount:
                record.discount_perc = (record.discount_amount / record.price) * 100

    @api.onchange('discount', 'lpo_discounted_price')
    def _onchange_discount_amounts(self):
        for record in self:
            if record.discount:
                record.discount_per = (record.discount / record.price) * 100


    @api.depends('lpo_sales_price', 'lpo_net_price')
    def _compute_lpo_balance(self):
        for rec in self:
            rec.lpo_balance = rec.lpo_sales_price - rec.lpo_net_price

    @api.depends('lpo_net_price', 'taxes_id')
    def _compute_lpo_price_vat(self):
        for rec in self:
            total = rec.lpo_net_price
            tax_amount_total = 0

            if rec.taxes_id and rec.lpo_net_price:
                for tax in rec.taxes_id:
                    if tax.amount_type == 'percent':
                        tax_amount_total += (rec.lpo_net_price * tax.amount / 100.0)
                    else:
                        # Fixed tax amount type if needed
                        tax_amount_total += tax.amount

            rec.lpo_price_vat = total + tax_amount_total


    def action_open_billing_wizard(self):
        """Open the milestone billing wizard."""
        self.ensure_one()

        # Preload wizard lines for each PO line
        wizard = self.env['purchase.billing.wizard'].create({
            'purchase_id': self.id,
            'line_ids': [(0, 0, {
                'purchase_order_line_id': line.id,
            }) for line in self.order_line]
        })

        return {
            'name': 'Create Bill',
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.billing.wizard',
            'view_mode': 'form',
            'target': 'new',
            'res_id': wizard.id,
        }

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_purchase_order_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Purchase Order!")
        return super(PurchaseOrder, self).unlink()

    def _compute_get_payment_state(self):
        """ get purchase order payment status """
        for rec in self:
            if rec.invoice_ids:
                amount_residual = abs(sum(rec.invoice_ids.mapped('amount_residual_signed')))
                all_paid = all(status == 'partial' for status in rec.invoice_ids.mapped('payment_state'))
                all_not_paid = all(status == 'not_paid' for status in rec.invoice_ids.mapped('payment_state'))
                if rec.amount_total == amount_residual:
                    rec.payment_state = 'paid' if all_paid else 'not_paid' if all_not_paid else 'partial'
                else:
                    rec.payment_state = 'not_paid' if all_not_paid else 'partial'
            else:
                rec.payment_state = 'not_paid'

    @api.depends('bill_line_ids')
    def _get_billed_status(self):
        """ get purchase order billed status """
        for rec in self:
            billing_status = 'no'
            record = sum(rec.bill_line_ids.mapped('percent'))
            if record == 0:
                billing_status = 'no'
            elif record == 1.0:
                billing_status = 'invoiced'
            else:
                billing_status = 'to invoice'
            rec.write({'billing_status': billing_status})

    def create_bill_from_lpo(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("kg_purchase.action_view_create_bill_wizard")
        action['context'] = {
            'default_purchase_id': self.id,

        }
        return action

    def image_data_get_sign(self):
        if self.env.ref('kg_hrms.group_general_manager').users.ids:
            usr = self.sudo().env.ref('kg_hrms.group_general_manager').users.ids[0]
            name = self.sudo().env['res.users'].browse(usr)
            return name.sudo().sign_signature
        else:
            return ""

    def gm_usr(self):
        if self.env.ref('kg_hrms.group_general_manager').users.ids:
            usr = self.env.ref('kg_hrms.group_general_manager').users.ids[0]
            name = self.env['res.users'].browse(usr).name
            return name
        else:
            return ""

    def get_approvar_sign(self):
        purchase_limit_amount = float(
            self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
        purchase_order_amount = self.amount_total
        if purchase_order_amount <= purchase_limit_amount:
            return self.sudo().approved_by.sign_signature if self.sudo().approved_by.sign_signature else ""
        else:
            if self.env.ref('kg_hrms.group_general_manager').users.ids:
                usr = self.sudo().env.ref('kg_hrms.group_general_manager').users.ids[0]
                name = self.sudo().env['res.users'].browse(usr)
                return name.sudo().sign_signature
            else:
                return ""

    def get_approval_usr(self):
        purchase_limit_amount = float(
            self.env['ir.config_parameter'].sudo().get_param('kg_purchase.purchase_amount'))
        purchase_order_amount = self.amount_total
        if purchase_order_amount <= purchase_limit_amount:
            return self.approved_by.name if self.approved_by else ""
        else:
            if self.env.ref('kg_hrms.group_general_manager').users.ids:
                usr = self.env.ref('kg_hrms.group_general_manager').users.ids[0]
                name = self.env['res.users'].browse(usr).name
                return name
            else:
                return ""

    @api.model_create_multi
    def create(self, vals_list):
        for i in vals_list:
            req_for_quo = self.env['ir.sequence'].next_by_code('final.purchase.order.seq.code')
            update_seq = {'name': req_for_quo}
            i.update(update_seq)
        res = super(PurchaseOrder, self).create(vals_list)
        return res

    # def button_confirm(self):
    #     res = super(PurchaseOrder, self).button_confirm()
    #     # if self.state == 'purchase':
    #     #     self.name = self.env['ir.sequence'].next_by_code('kg.purchase.order.seq.code')
    #     return res

    # revision reference in po
    parent_id = fields.Many2one('purchase.order')
    def copy(self, default=None):
        default = default or {}
        default.update({
            'parent_id': self.id,
        })
        return super(PurchaseOrder, self).copy(default=default)
    def get_parent(self):
        self.ensure_one()
        parent_order = self.parent_id
        if parent_order:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Parent Order',
                'view_mode': 'tree,form',
                'res_model': 'purchase.order',
                'domain': [('id', '=', parent_order.id)],
                'context': "{'create': False}"
            }

    child_counts = fields.Integer('Child Count', compute='compute_childs')

    def compute_childs(self):
        for rec in self:
            count = rec.env['purchase.order'].search_count([('parent_id', '=', rec.id)])
            rec.write({
                'child_counts': count
            })

    def get_childs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Parent Order',
            'view_mode': 'tree,form',
            'res_model': 'purchase.order',
            'domain': [('parent_id', '=', self.id)],
            'context': "{'create': False}"
        }

    # def button_cancel(self):
    #     res = super().button_cancel()
    #     for line in self.invoice_line_ids:
    #         line.purchase_line_id.qty_received -= line.quantity
    #         line.purchase_line_id.qty_invoiced -= line.quantity
    #     return res

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    is_select = fields.Boolean(string='Selected', default=True)
    qty_received = fields.Float("Received Qty", compute='_compute_qty_received', inverse='_inverse_qty_received',
                                compute_sudo=True, store=True,
                                digits=(16, 8))
    qty_to_invoice = fields.Float(compute='_compute_qty_invoiced', string='To Invoice Quantity', store=True,
                                  readonly=True,
                                  digits=(16, 8))

    qty_invoiced = fields.Float(compute='_compute_qty_invoiced', string="Billed Qty", digits=(16, 8),
                                store=True)

    billed_qty = fields.Float(string="Billed Qty", default=0.0, copy=False, digits=(16, 8))

    def _prepare_account_move_line(self, move=False):
        vals = super()._prepare_account_move_line(move)

        # override quantity if using milestone billing
        if self.qty_invoiced:
            vals['quantity'] = self.qty_invoiced

        return vals

    remaining_qty = fields.Float(string="Remaining Qty", compute="_compute_remaining_qty", copy=False, digits=(16, 8))

    @api.depends('product_qty', 'qty_invoiced')
    def _compute_remaining_qty(self):
        for line in self:
            line.remaining_qty = max(line.product_qty - line.qty_invoiced, 0.0)

    def _compute_qty_invoiced(self):
        for line in self:
            # compute qty_invoiced
            qty = 0.0
            for inv_line in line._get_invoice_lines():
                if inv_line.move_id.state not in ['cancel'] or inv_line.move_id.payment_state == 'invoicing_legacy':
                    if inv_line.move_id.move_type == 'in_invoice':
                        qty += inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom,
                                                                         round=False)
                    elif inv_line.move_id.move_type == 'in_refund':
                        qty -= inv_line.product_uom_id._compute_quantity(inv_line.quantity, line.product_uom,
                                                                         round=False)
            line.qty_invoiced = qty

            # compute qty_to_invoice
            if line.order_id.state in ['purchase', 'done']:
                if line.product_id.purchase_method == 'purchase':
                    line.qty_to_invoice = line.product_qty - line.qty_invoiced
                else:
                    line.qty_to_invoice = line.qty_received - line.qty_invoiced
            else:
                line.qty_to_invoice = 0

    @api.onchange('is_select')
    def onchange_is_select(self):
        for rec in self:
            if not rec.is_select:

                rec.price_unit = 0
            else:
                rec._compute_price_unit_and_date_planned_and_name()


    # @api.depends('product_qty', 'product_uom', 'company_id')
    # def _compute_price_unit_and_date_planned_and_name(self):
    #     for line in self:
    #         if not line.product_id or line.invoice_lines or not line.company_id:
    #             continue
    #         params = {'order_id': line.order_id}
    #         seller = line.product_id._select_seller(
    #             partner_id=line.partner_id,
    #             quantity=line.product_qty,
    #             date=line.order_id.date_order and line.order_id.date_order.date() or fields.Date.context_today(line),
    #             uom_id=line.product_uom,
    #             params=params)
    #
    #         if seller or not line.date_planned:
    #             line.date_planned = line._get_date_planned(seller).strftime(DEFAULT_SERVER_DATETIME_FORMAT)
    #
    #         # If not seller, use the standard price. It needs a proper currency conversion.
    #         if not seller:
    #             unavailable_seller = line.product_id.seller_ids.filtered(
    #                 lambda s: s.partner_id == line.order_id.partner_id)
    #             if not unavailable_seller and line.price_unit and line.product_uom == line._origin.product_uom:
    #                 # Avoid to modify the price unit if there is no price list for this partner and
    #                 # the line has already one to avoid to override unit price set manually.
    #                 continue
    #             po_line_uom = line.product_uom or line.product_id.uom_po_id
    #             price_unit = line.env['account.tax']._fix_tax_included_price_company(
    #                 line.product_id.uom_id._compute_price(line.product_id.standard_price, po_line_uom),
    #                 line.product_id.supplier_taxes_id,
    #                 line.taxes_id,
    #                 line.company_id,
    #             )
    #             price_unit = line.product_id.currency_id._convert(
    #                 price_unit,
    #                 line.currency_id,
    #                 line.company_id,
    #                 line.date_order or fields.Date.context_today(line),
    #                 False
    #             )
    #             line.price_unit = float_round(price_unit, precision_digits=max(line.currency_id.decimal_places,
    #                                                                            self.env[
    #                                                                                'decimal.precision'].precision_get(
    #                                                                                'Product Price')))
    #             continue
    #
    #         price_unit = line.env['account.tax']._fix_tax_included_price_company(seller.price,
    #                                                                              line.product_id.supplier_taxes_id,
    #                                                                              line.taxes_id,
    #                                                                              line.company_id) if seller else 0.0
    #         price_unit = seller.currency_id._convert(price_unit, line.currency_id, line.company_id,
    #                                                  line.date_order or fields.Date.context_today(line), False)
    #         price_unit = float_round(price_unit, precision_digits=max(line.currency_id.decimal_places,
    #                                                                   self.env['decimal.precision'].precision_get(
    #                                                                       'Product Price')))
    #         line.price_unit = seller.product_uom._compute_price(price_unit, line.product_uom)
    #
    #         # record product names to avoid resetting custom descriptions
    #         default_names = []
    #         vendors = line.product_id._prepare_sellers({})
    #         for vendor in vendors:
    #             product_ctx = {'seller_id': vendor.id, 'lang': get_lang(line.env, line.partner_id.lang).code}
    #             default_names.append(line._get_product_purchase_description(line.product_id.with_context(product_ctx)))
    #         if not line.name or line.name in default_names:
    #             product_ctx = {'seller_id': seller.id, 'lang': get_lang(line.env, line.partner_id.lang).code}
    #             line.name = line._get_product_purchase_description(line.product_id.with_context(product_ctx))
