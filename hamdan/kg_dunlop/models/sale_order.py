# -*- coding: utf-8 -*-

from odoo import models, fields, api, _, exceptions
from datetime import date, datetime
from odoo.tests import Form
from odoo.exceptions import AccessDenied, UserError, ValidationError
from odoo.tools import formatLang
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class SaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ['sale.order', 'approval.mixin']

    is_sale_return = fields.Boolean("Sale Return", default=False, copy=True)
    show_req_credit = fields.Boolean('Show Request credit', compute="_compute_show_req_credit", default=False,
                                     copy=False)
    is_credit_customer = fields.Boolean('Is credit customer', related='partner_id.is_credit_customer', default=False)
    sale_id = fields.Many2one('sale.order', "Sale Reference",
                              domain="['&', '&',('is_sale_return', '=', False), ('partner_id', '=', partner_id),('return_status','=',False)]")
    return_status = fields.Boolean('Return status', default=False)
    return_count = fields.Char("Return", compute="_compute_return_count")
    inv_count = fields.Char("Invoice", compute="_get_inv_count")
    show_return = fields.Boolean("Show return", default=False)
    show_inv = fields.Boolean("show inv", default=False)
    hide_both = fields.Boolean("hide both", default=False)
    partner_vehicle_id = fields.Many2one('partner.vehicle', "Vehicle", domain="[('partner_id', '=', partner_id)]")
    state = fields.Selection(
        selection_add=[('return', 'Returned'), ('rejected', 'Rejected'), ('customer_approval', 'Customer Approval')], )
    odo_meter_val = fields.Float('Odometer Reading')
    is_dunlop = fields.Boolean(string="Is Dunlop", related='company_id.dunlop')
    lpo = fields.Char(string='LPO Reference', copy=False)
    lpo_attachment_id = fields.Binary('LPO Attachment')
    lpo_date = fields.Date(string='LPO Date')
    partner_credit_limit = fields.Float(string='Partner Limit', related='partner_id.credit_limit')
    sale_return_reason = fields.Text(string='Sale Return Reason')
    discount_limit_warning = fields.Text(
        compute='_compute_discount_limit_warning',
        groups="account.group_account_invoice,account.group_account_readonly",
    )
    is_limit_exceed = fields.Boolean(string="Is Limit Exceed", default=False, copy=False)
    customer_approved = fields.Boolean(string="Customer Approved", default=False, copy=False)

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    discount_id = fields.Many2one('update.discount')
    is_ministry = fields.Boolean('Ministry')
    sale_sequence = fields.Char("Sale sequence")
    desc = fields.Char(string="Description")
    # type_of_sale_id = fields.Many2one('sale.type', string="Type Of Sale")

    @api.depends('partner_id')
    def _compute_cr_expiry(self):
        for rec in self:
            rec.cr_expired = False
            if rec.partner_id.is_credit_customer:
                cr_data = rec.partner_id.sponsor_doc_ids
                for data in cr_data:
                    if cr_data and data.doc_expiry_date and data.doc_expiry_date < date.today():
                        rec.cr_expired = True
                        break

    cr_expired = fields.Boolean(default=False, string="CR expired", compute='_compute_cr_expiry')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id.business_group_id:
            if self.partner_id.business_group_id.is_ministry:
                self.is_ministry = True
            else:
                self.is_ministry = False
        else:
            self.is_ministry = False
        # if self.partner_id:
        #     self.type_of_sale_id = self.partner_id.business_group_id.type_of_sale_id.id

    is_req_for_approval = fields.Boolean(default=True, copy=False)
    is_gm_approved = fields.Boolean(default=False, copy=False)

    def _get_limit(self):
        limit = self.env['ir.config_parameter'].sudo().get_param('kg_dunlop.discount_limit')
        return limit

    requested_discount_limit = fields.Float(string="Requested Discount Limit", default=_get_limit)

    _sql_constraints = [
        ('lpo_uniq', 'area in unique (lpo)', 'LPO must be unique.')
    ]

    @api.depends('order_line.discount')
    def _compute_discount_limit_warning(self):
        self.discount_limit_warning = False
        for rec in self.order_line:
            discount = rec.discount
            dis_limit = self.requested_discount_limit
            self.discount_limit_warning = self._build_limit_warning_message(discount, dis_limit)

    def _build_limit_warning_message(self, discount, dis_limit):
        ''' Build the warning message that will be displayed in a yellow banner on top of the current record
            if the partner exceeds a credit limit (set on the company or the partner itself).
            :param record:                  The record where the warning will appear (Invoice, Sales Order...).
            :param updated_credit (float):  The partner's updated credit limit including the current record.
            :return (str):                  The warning message to be showed.
        '''
        if discount > dis_limit:
            self.is_limit_exceed = True
            msg = _('This reached its discount Limit of : %s',
                    formatLang(self.env, dis_limit))
        else:
            msg = ''
        return msg

    def action_customer_approval(self):
        """ action to change the state from sale order to Customer Approval"""
        self.customer_approved = True
        self.action_confirm()

    @api.depends('sale_id.picking_ids')
    def _compute_return_count(self):
        """ computing the count of return"""
        for order in self:
            if order.is_sale_return:
                order.return_count = len(order.sale_id.picking_ids)
            else:
                order.return_count = -1

    @api.depends('sale_id.order_line.invoice_lines')
    def _get_inv_count(self):
        for order in self:
            if order.is_sale_return:
                invoices = order.sale_id.order_line.invoice_lines.move_id.filtered(
                    lambda r: r.move_type in ('out_invoice', 'out_refund'))
                order.invoice_ids = invoices
                order.inv_count = len(invoices)
            else:
                order.inv_count = -1

    # @api.model_create_multi
    # def create(self, vals_list):
    #     """ sequence for sale return"""
    # for vals in vals_list:
    #     if vals.get('is_sale_return'):
    #         vals['name'] = self.env['ir.sequence'].next_by_code('sale.return') or _('New')
    # res = super(SaleOrder, self).create(vals_list)
    # for vals in vals_list:
    #     if vals.get('partner_vehicle_id') and vals.get('odo_meter_val'):
    #         res.partner_id.write({'partner_vehicle_ids': [(0, 0, {
    #             'name': res.name,
    #             'partner_id': res.partner_id.id,
    #             'odo_meter_val': res.odo_meter_val,
    #             'date': date.today(),
    #         })]})
    # return res

    def write(self, vals):
        """ restrict changes in SO after approval"""
        res = super(SaleOrder, self).write(vals)
        if self.is_done == 'True':
            raise UserError(_("You cannot make any changes in the Sale Order as it was already Approved"))
        return res

    def action_update_discount(self):
        lines = [(5, 0, 0)]
        for rec in self.order_line:
            vals = {
                'sale_line_id': rec.id,
                'product_id': rec.product_template_id.id,
                'requesting_discount': rec.discount
            }
            lines.append((0, 0, vals))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Update Discount',
            'res_model': 'update.discount',
            'view_type': 'form',
            'view_mode': 'form',
            'view_id': self.env.ref('kg_dunlop.view_update_discount_form').id,
            'target': 'current',
            'context': {
                'default_date': date.today(),
                'default_company_id': self.company_id.id,
                'default_sale_id': self.id,
                'default_discount_ids': lines,
                'default_previous_discount_limit': self.requested_discount_limit
            }
        }

    def action_request_credit(self):
        credit_managers = self.env.ref('kg_base.hamdan_group_credit_manager').users
        for manager in credit_managers:
            self.activity_schedule(
                'kg_dunlop.so_credit_limit_mail_activity',
                user_id=manager.id,
                note=f'The credit limit exceeded for the customer {self.partner_id.name}')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Request Credit limit',
            'res_model': 'update.credit.limit',
            'view_type': 'form',
            'view_mode': 'form',
            'view_id': self.env.ref('partner_credit_limit.view_update_credit_limit_form').id,
            'target': 'current',
            'context': {
                'default_requested_user_id': self.user_id.id,
                'default_partner_id': self.partner_id.id,
                # 'default_date': date.today(),
                'default_company_id': self.company_id.id,
                'default_sale_order_id': self.id
                # 'default_amount': self.partner_id.credit + self.amount_total,
            }
        }

    def action_update_payment_term(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Update Payment Term',
            'res_model': 'update.payment.term',
            'view_type': 'form',
            'view_mode': 'form',
            'view_id': self.env.ref('kg_dunlop.view_payment_term_form').id,
            'target': 'current',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_date': date.today(),
                'default_company_id': self.company_id.id,
                'default_sale_id': self.id,
                'default_previous_payment_term_id': self.payment_term_id.id
            }
        }

    @api.depends('partner_id')
    def _compute_show_req_credit(self):
        for rec in self:
            if rec.partner_id.is_credit_customer:
                partner_credit_limit = rec.partner_id.credit_limit
                current_due_credit = rec.partner_id.total_due
                if current_due_credit > partner_credit_limit and rec.partner_id.company_type == 'company':
                    rec.show_req_credit = True
                else:
                    rec.show_req_credit = False
            else:
                rec.show_req_credit = False
            #     if rec.partner_credit_warning:
            #         rec.show_req_credit = True
            #     else:
            #         rec.show_req_credit = False
            # else:
            #     rec.show_req_credit = False

    @api.onchange('sale_id')
    def _onchange_sale_id(self):
        """ updating sale order line based on the sale reference"""
        if self.sale_id:
            return_lines = [(5, 0, 0)]
            for rec in self.sale_id.order_line:
                vals = {
                    'product_id': rec.product_id.id,
                    'name': rec.name if rec.name else rec.product_id.name,
                    'product_uom_qty': rec.product_uom_qty,
                    'price_unit': rec.price_unit,
                    'price_subtotal': rec.price_subtotal,
                    'tax_id': [(6, 0, rec.tax_id.ids)]
                }
                return_lines.append((0, 0, vals))
            branch_id = self.sale_id.branch_id.id
            if not branch_id:
                branch_id = False

            self.write({
                'branch_id': branch_id,
                'order_line': return_lines
            })

            # To fix the issue regarding the tax which is not automatically adding inside the orderline
            # for rec in self.sale_id.order_line:
            #     self.write({'order_line': [(0, 0, {'tax_id': [(6, 0, rec.tax_id.ids)]})]})

    def action_return(self):
        """ function of button action for Sales return"""
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("Please get the Sales Return Approved to proceed further"))
            for order in rec.order_line:
                if order.return_qty == 0.0:
                    raise UserError(_("Please enter a valid Return Quantity"))
                if order.return_qty > order.product_uom_qty:
                    raise UserError(_("Return Quantity cannot be greater than Ordered Quantity"))
            if not rec.sale_id.picking_ids:
                raise UserError(_("Please complete the delivery before returning the order"))
            if rec.return_status == True or rec.sale_id.return_status == True:
                raise UserError(_("The Products are already returned."))
            pick_id = self.env['stock.picking'].search([('sale_id', '=', rec.sale_id.id)])
            for picking in pick_id:
                stock_return_picking_form = Form(
                    self.env['stock.return.picking'].with_context(active_id=picking.id,
                                                                  active_model='stock.picking'))
                return_wiz = stock_return_picking_form.save()
            for return_move in return_wiz.product_return_moves:
                for line in rec.order_line:
                    if line.product_id == return_move.product_id:
                        return_move.write({
                            'quantity': line.return_qty,
                            'to_refund': True
                        })
            res = return_wiz.create_returns()
            return_pick = self.env['stock.picking'].browse(res['res_id'])
            for stock in return_pick.move_line_ids:
                for line in rec.order_line:
                    if line.product_id == stock.product_id and stock.qty_done:
                        stock.write({
                            'quantity': line.return_qty,
                            'to_refund': True
                        })
            # return_pick.move_line_ids.qty_done = line.return_qty
            return_pick.approve()  # approve return
            return_pick.button_validate()  # validate return
            rec.write({
                'return_status': True,
                'state': 'return'
            })
            rec.sale_id.return_status = True
            if rec.sale_id.invoice_ids:
                for inv in rec.sale_id.invoice_ids:
                    if inv.state == 'posted':
                        credit_note_wizard = self.env['account.move.reversal'].with_context(active_ids=inv.ids,
                                                                                            active_model='account.move').create(
                            {
                                'refund_method': 'refund',
                                'reason': 'Sale return Refund',
                                'date_mode': 'entry',
                                'journal_id': inv.journal_id.id,
                            })
                        action = credit_note_wizard.reverse_moves()
                        reverse_invoice = self.env['account.move'].browse(action['res_id'])
                        for rev_inv in reverse_invoice.invoice_line_ids:
                            for line in rec.order_line:
                                if line.product_id == rev_inv.product_id:
                                    rev_inv.write({
                                        'quantity': line.return_qty,
                                    })
                        reverse_invoice.approve()
                        reverse_invoice.action_post()

    def action_view_return(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")
        pickings = self.sale_id.picking_ids
        if len(pickings) > 1:
            action['domain'] = [('id', 'in', pickings.ids)]
        elif pickings:
            form_view = [(self.env.ref('stock.view_picking_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = pickings.id

        picking_id = pickings.filtered(lambda l: l.picking_type_id.code == 'outgoing')
        if picking_id:
            picking_id = picking_id[0]
        else:
            picking_id = pickings[0]
        action['context'] = dict(self._context, default_partner_id=self.sale_id.partner_id.id,
                                 default_picking_type_id=picking_id.picking_type_id.id,
                                 default_origin=self.sale_id.name,
                                 default_group_id=picking_id.group_id.id)
        return action

    def action_credit_note(self):
        invoices = self.sale_id.mapped('invoice_ids')
        action = self.env['ir.actions.actions']._for_xml_id('account.action_move_out_invoice_type')
        if len(invoices) > 1:
            action['domain'] = [('id', 'in', invoices.ids)]
        elif len(invoices) == 1:
            form_view = [(self.env.ref('account.view_move_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = invoices.id
        else:
            action = {'type': 'ir.actions.act_window_close'}

        context = {
            'default_move_type': 'out_invoice',
        }
        if len(self) == 1:
            context.update({
                'default_partner_id': self.sale_id.partner_id.id,
                'default_partner_shipping_id': self.sale_id.partner_shipping_id.id,
                'default_invoice_payment_term_id': self.sale_id.payment_term_id.id or self.sale_id.partner_id.property_payment_term_id.id or
                                                   self.env['account.move'].default_get(
                                                       ['invoice_payment_term_id']).get('invoice_payment_term_id'),
                'default_invoice_origin': self.sale_id.name,
                'default_user_id': self.sale_id.user_id.id,
            })
        action['context'] = context
        return action

    def action_quotation_send(self):
        res = super(SaleOrder, self).action_quotation_send()
        for rec in self:
            if rec.is_done == False:
                raise UserError(_("The Quotation is not Approved to Send to the Customer"))
        return res

    def action_confirm(self):
        for rec in self:
            if rec.is_done == False and rec.company_id.dunlop:
                raise UserError(_("You cannot Confirm the Sale order without the Approval"))
            if not rec.lpo and rec.company_id.dunlop:
                raise UserError(_("Fill LPO Details"))
            if rec.partner_id.partner_status == 'credit_hold':
                raise UserError(_("Partner is on Credit Hold "))
            if rec.show_req_credit:
                raise UserError("Partner Credit limit exceeded, Please Request credit to Confirm the Order")
            if rec.sale_id:
                rec.write({'is_done': False})
            self.state = 'customer_approval'
        res = super(SaleOrder, self).action_confirm()
        return res

    def approve(self):
        res = super(SaleOrder, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.is_gm_approved = True
            if self.is_dunlop:
                self.state = 'customer_approval'
            else:
                self.action_confirm()
        return res

    def request(self):
        for rec in self:
            # if not rec.partner_id.business_group_id or not rec.partner_id.business_group_id.type_of_sale_id:
            #     raise UserError(_("The Customer does not have a sale type in the Business Partner Group."))
            # if not rec.type_of_sale_id:
            #     raise UserError(_("Please Add Type of Sale."))
            rec.is_req_for_approval = False
            if rec.partner_id.is_credit_customer:
                partner_credit_limit = rec.partner_id.credit_limit
                partner_over_credit = rec.partner_id.over_credit
                current_due_credit = rec.partner_id.sudo().total_due
                if current_due_credit > partner_credit_limit and not partner_over_credit:
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'title': _("Credit Limit Exceeded"),
                            'message': _(
                                f"Credit limit exceeded for the customer {rec.partner_id.name}. Please request additional credit for the customer."),
                            'sticky': False,
                            'type': 'danger'

                        }}
            if not rec.partner_id.business_group_id.sales_revenue_acc_id:
                raise ValidationError(
                    _('Please select a Sales Revenue account for %s\'s  business group.') % rec.partner_id.name)
        res = super(SaleOrder, self).request()
        for rec in self.order_line:
            discount = rec.discount
            dis_limit = self.requested_discount_limit
            is_discount_approved = False
            discount_approval = self.env['update.discount.line'].search([('sale_line_id', '=', rec.id)])
            if discount_approval and discount_approval.line_id.state == 'done':
                is_discount_approved = True
            if discount > dis_limit and not is_discount_approved:
                raise UserError(_("This discount is not allowed, You need to get approval"))
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company = self.env.company
            branch_id = vals.get('branch_id')
            if not branch_id and (company.dunlop or company.transport):
                raise ValidationError(_('Please Add Branch'))
            if not company.head_quarters:
                if not branch_id:
                    if vals.get('name', 'New') == 'New':
                        if vals.get('is_sale_return'):
                            vals['name'] = f"SRTL{self.env['ir.sequence'].next_by_code('sale.order.return.tl') or '/'}"
                        else:
                            vals['name'] = f"SQTL{self.env['ir.sequence'].next_by_code('sale.quotation.tl') or '/'}"
                else:
                    branch = self.env['res.branch'].browse(branch_id)
                    if vals.get('name', 'New') == 'New':
                        if vals.get('is_sale_return'):
                            if not branch.sr_sequence_id or not branch.sr_sequence_id.prefix:
                                raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                            else:
                                vals['name'] = branch.sr_sequence_id.next_by_id(sequence_date=vals.get('date_order'))
                        else:
                            if not branch.qt_sequence_id or not branch.qt_sequence_id.prefix:
                                raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                            vals['name'] = branch.qt_sequence_id.next_by_id(sequence_date=vals.get('date_order'))
            else:
                if vals.get('name', 'New') == 'New':
                    if vals.get('is_sale_return'):
                        vals['name'] = f"SRHQ{self.env['ir.sequence'].next_by_code('sale.order.return.hq') or '/'}"
                    else:
                        vals['name'] = f"SQHQ{self.env['ir.sequence'].next_by_code('sale.quotation.hq') or '/'}"

            vals['sale_sequence'] = vals['name']
            res = super(SaleOrder, self.with_context(company_id=company)).create(vals)
            if vals.get('partner_vehicle_id') and vals.get('odo_meter_val'):
                res.partner_id.write({'partner_vehicle_ids': [(0, 0, {
                    'name': res.name,
                    'partner_id': res.partner_id.id,
                    'odo_meter_val': res.odo_meter_val,
                    'date': date.today(),
                })]})
            if res['cr_expired'] == True:
                raise UserError(_("The CR Document has expired for the customer"))
        return res

    def action_confirm(self):
        if self.company_id.travel_tourism == True and not self.order_line:
            raise exceptions.ValidationError("You cannot save the record without any order lines.")
        company = self.env.company
        branch_id = self.branch_id
        if not branch_id and (company.dunlop or company.transport):
            raise ValidationError(_('Please Add Branch'))
        if not company.head_quarters:
            if not branch_id:
                sequence = f"SOTS{self.env['ir.sequence'].next_by_code('sale.order.tl') or '/'}"
            else:
                if not branch_id.so_sequence_id or not branch_id.so_sequence_id.prefix:
                    raise ValidationError(_('Please Add Reference Sequence And Prefix'))
                sequence = branch_id.so_sequence_id.next_by_id(sequence_date=self.date_order)
        else:
            sequence = f"SOHQ{self.env['ir.sequence'].next_by_code('sale.order.hq') or '/'}"

        # if not self.branch_id and (self.env.company.dunlop or self.env.company.transport):
        #     raise ValidationError(_('Please Add Branch'))
        # branch_code = self.branch_id.code if self.branch_id else ''
        #
        # if self.company_id.dunlop == True:
        #     sequence = f"SODLP{branch_code}{self.env['ir.sequence'].next_by_code('sale.order.dun') or '/'}"
        # elif self.company_id.transport == True:
        #     sequence = f"SOTS{branch_code}{self.env['ir.sequence'].next_by_code('sale.order.ts') or '/'}"
        # elif self.company_id.travel_tourism == True:
        #     if not self.order_line:
        #         raise exceptions.ValidationError("You cannot save the record without any order lines.")
        #     sequence = f"SOTS{branch_code}{self.env['ir.sequence'].next_by_code('sale.order.tl') or '/'}"
        # elif self.company_id.head_quarters == True:
        #     sequence = f"SOHQ{branch_code}{self.env['ir.sequence'].next_by_code('sale.order.hq') or '/'}"
        self.name = sequence
        res = super(SaleOrder, self).action_confirm()
        if self.warehouse_id.code == "GHA1" and self.picking_ids:
            for picking in self.picking_ids:
                picking.location_id = picking.picking_type_id.default_location_src_id.id
        return res

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.desc:
            invoice_vals.update({'desc': self.desc})
        return invoice_vals

    def action_draft(self):
        res = super(SaleOrder, self).action_draft()
        self.reset()
        self.is_req_for_approval = True
        self.customer_approved = False
        self.is_gm_approved = False
        return res


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.depends('product_template_id', 'company_id')
    def _compute_unit_price(self):
        for rec in self:
            if rec.order_id.is_dunlop:
                order = rec.order_id
                rec.unit_price = rec.product_template_id.list_price
                if order.pricelist_id and rec.product_id:
                    rec.unit_price = rec._get_pricelist_price()
            else:
                rec.unit_price = False

    return_qty = fields.Float('Return Qty', store=True)
    is_sale_return = fields.Boolean("Is Sale return", related='order_id.is_sale_return')
    image_1920 = fields.Image("", related='product_id.image_1920')
    unit_price = fields.Float(string="Price", compute="_compute_unit_price", readonly=False, help='Not required')
    discount_amt = fields.Float(string="Discount Amount")

    # new_unit_price = fields.Float(string="new price")

    # sub_total = fields.Float(string="Sub Total")

    # @api.onchange('unit_price')
    # def _get_sale_order_line_discount_amt(self):
    #     for rec in self:
    #         if rec.order_id.is_dunlop:
    #             rec.discount_amt = rec.price_unit - rec.unit_price
    #             if rec.price_unit != 0 and rec.unit_price != 0:
    #                 rec.discount = (rec.discount_amt / rec.price_unit) * 100

    # @api.depends('product_uom_qty', 'discount', 'price_unit', 'tax_id', 'unit_price')
    # def _compute_amount(self):
    #     res = super(SaleOrderLine, self)._compute_amount()
    #     for rec in self:
    #         if rec.unit_price > rec.price_unit:
    #             rec.discount_amt = rec.unit_price - rec.price_unit
    #             rec.discount = (rec.discount_amt / rec.unit_price) * 100
    #         # else:
    #         #     rec.discount_amt = 0
    #         #     rec.discount = 0
    #     return res


class BrandPivot(models.Model):
    _inherit = 'sale.report'

    brand_id = fields.Many2one('product.brand', string='Brand')
    origin_id = fields.Many2one('res.country', string='Origin')

    def _select_additional_fields(self):
        res = super()._select_additional_fields()
        res['brand_id'] = "t.brand_id"
        res['origin_id'] = "t.origin_id"
        return res

    def _group_by_sale(self):
        res = super()._group_by_sale()
        res += """,
            t.brand_id,t.origin_id"""
        return res


class BusinessPartnerGroup(models.Model):
    _inherit = 'business.group'

    is_ministry = fields.Boolean(string='Ministry')
    # type_of_sale_id = fields.Many2one('sale.type', string="Type Of Sale")
    sales_revenue_acc_id = fields.Many2one('account.account', string="Sales revenue Account")
