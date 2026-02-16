# -*- coding: utf-8 -*-
from collections import defaultdict

from odoo import api, fields, models, tools, _, exceptions, Command
from odoo.exceptions import UserError, AccessError
from itertools import groupby
from odoo.exceptions import ValidationError



class SaleOrder(models.Model):
    _inherit = "sale.order"

    enquiry_id = fields.Many2one('sale.enquiry', string="Enquiry", help="Enquiry linked with sale order")
    ticket_type = fields.Selection(related='enquiry_id.ticket_type')
    vendor_id = fields.Many2one('res.partner', string="Vendor", help="Vendor")
    is_travel_tourism = fields.Boolean('IsTravelTourism', compute='compute_is_travel_tourism', help="IsTravelTourism")
    purchase_bil_count = fields.Integer('BilCount', compute='compute_bil_count', help="BilCount")
    is_purchase_required = fields.Boolean("Purchase Required", default=True, compute="_compute_purchase_required")
    cancel_ticket_ids = fields.One2many('account.move', 'sale_id', ondelete="cascade")
    ticket_count = fields.Integer(compute="_compute_ticket_count")
    total_cost = fields.Float('Total Cost', compute='_compute_total_cost')

    @api.depends('amount_untaxed', 'margin')
    def _compute_total_cost(self):
        for record in self:
            record.total_cost = record.amount_untaxed - record.margin

    def get_cancel_ticket(self):
        """Storing the cancel ticket"""
        return {
            'name': 'Credit Note',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', '=', self.cancel_ticket_ids.ids)],
        }

    def _compute_ticket_count(self):
        """Getting the count of cancel ticket"""
        self.ticket_count = len(self.cancel_ticket_ids.ids)

    def action_cancel(self):
        """Action for cancel,by cancelling the related credit should be cancel"""
        if self.delivery_count >= 1 and self.invoice_count >= 1:
            raise ValidationError(_('Cannot cancel sale orders that have been invoiced and delivered.'))
        res = super(SaleOrder, self).action_cancel()
        for rec in self.cancel_ticket_ids:
            rec.button_cancel()
        return res

    @api.depends('order_line')
    def _compute_purchase_required(self):
        """For check it there purchase order exist or not"""
        for so in self:
            so.is_purchase_required = True
            if so.ticket_type == 'rental':
                own_vehicle = so.order_line.filtered(lambda x: x.rental_vehicle_type == 'own')
                external = so.order_line.filtered(lambda x: x.rental_vehicle_type == 'external')
                if own_vehicle:
                    so.is_purchase_required = False
                elif own_vehicle and external:
                    so.is_purchase_required = True
            if so.order_line.mapped('purchase_line_ids'):
                so.is_purchase_required = False

    def action_confirm(self):
        """Confirm sale order and confirm tickets"""
        for rec in self:
            if rec.state in ['sale', 'done']:
                raise exceptions.ValidationError("The order has been confirmed!..")
        res = super(SaleOrder, self).action_confirm()
        if not self.order_line:
            raise exceptions.ValidationError("You cannot save the record without any order lines.")
        if self.is_travel_tourism:
            if self.enquiry_id:
                if self.ticket_type == 'rental':
                    if self.order_line.filtered(lambda x: x.rental_vehicle_type == 'own'):
                        self.order_line.filtered(lambda x: x.rental_id).mapped('rental_id').action_confirm()
                        return res
                pur_lines = self.order_line.mapped('purchase_line_ids')
                if not pur_lines:
                    raise UserError(_("Sale order can be confirmed only after the creation of a purchase order"))
                for pur_line in pur_lines:
                    not_purchased = pur_line.filtered(lambda x: x.order_id.state not in ['done', 'purchase'])
                    if not_purchased:
                        raise UserError(_("Need to confirm the purchase order first"))
                negative_margin = self.order_line.filtered(lambda x: x.margin < 0)
                if negative_margin:
                    raise UserError(_("Sales price cannot be less than the cost price"))
                self.order_line.filtered(lambda x: x.flight_ticket_id).mapped('flight_ticket_id').action_confirm()
                self.order_line.filtered(lambda x: x.bus_ticket_id).mapped('bus_ticket_id').action_confirm()
                self.order_line.filtered(lambda x: x.rental_id).mapped('rental_id').action_confirm()
            # else:
            #     return super(SaleOrder, self).action_confirm()
        return res

    @api.depends('order_line.invoice_lines.move_id')
    def compute_bil_count(self):
        """
        Compute bill count for Purchase
        :return:
        """
        for rec in self:
            rec.purchase_bil_count = 0
            purchase_order = rec._get_purchase_orders()
            rec.purchase_bil_count = len(purchase_order.mapped('order_line.invoice_lines.move_id'))

    def action_view_bills(self):
        purchase_order = self._get_purchase_orders()
        invoices = purchase_order.mapped('order_line.invoice_lines.move_id')
        return {
            'name': 'Bill',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', '=', invoices.ids)],
        }

    @api.depends('company_id')
    def compute_is_travel_tourism(self):
        """Function to determine whether company is travel & tourism"""
        for rec in self:
            rec.is_travel_tourism = False
            if rec.company_id.travel_tourism:
                rec.is_travel_tourism = True

    @api.onchange('company_id')
    def onchange_currency_id(self):
        for rec in self:
            if rec.company_id and rec.company_id.currency_id:
                rec.currency_id = rec.company_id.currency_id.id

    def action_create_po(self):
        """Confirm sale order and create a new PurchaseOrder"""
        # res = super(SaleOrder, self).action_confirm()
        for so in self:
            vendor_flag = False
            vendor_ids = so.order_line.mapped('vendor_id')
            if not vendor_ids:
                raise UserError('Please select a vendor.')
            for vendor_id in vendor_ids:
                order_lines = []
                if not vendor_flag:
                    order_line_ids = so.order_line.filtered(lambda l: l.vendor_id.id == vendor_id.id)
                else:
                    order_line_ids = so.order_line

                for line in order_line_ids:
                    order_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'name': line.name,
                        'product_qty': line.product_uom_qty,
                        'price_unit': line.price_unit,
                        'taxes_id': False,
                        'sale_line_id': line.id
                    }))
                name_orders = [so.name, so.enquiry_id.name]
                if order_lines:
                    self.env['purchase.order'].create({
                        'partner_id': vendor_id.id,
                        'company_id': so.company_id.id,
                        'date_order': fields.Date.today(),
                        'origin': ','.join(map(str, name_orders)),
                        'user_id': so.user_id.id,
                        'is_ticket_purchase': True,
                        'order_line': order_lines
                    })

    def _prepare_invoice(self):
        res = super(SaleOrder, self)._prepare_invoice()
        res['enquiry_id'] = self.enquiry_id.id
        return res

    def _get_invoiceable_lines(self, final=False):
        """Return the invoiceable lines for order self."""
        down_payment_line_ids = []
        invoiceable_lines_dict = defaultdict(lambda: {'line_ids': [], 'total_amount': 0.0, 'total_qty': 0.0})
        pending_section = None
        precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')

        if self.enquiry_id:
            transport_line_id = list(set(self.order_line.mapped('transport_line_id')))
            for trans in transport_line_id:
                product_lines = self.order_line.filtered(lambda line: line.transport_line_id.id == trans.id)
                if product_lines:
                    total_amount = sum(product_lines.mapped('price_unit'))
                    total_qty = sum(product_lines.mapped('product_uom_qty'))
                    chosen_line = product_lines[0]  # Choosing the first line for each product

                    invoiceable_lines_dict[trans.id]['line_ids'].append(chosen_line.id)
                    invoiceable_lines_dict[trans.id]['total_amount'] = total_amount
                    invoiceable_lines_dict[trans.id]['total_qty'] = total_qty

            invoiceable_line_ids = []
            for product_data in invoiceable_lines_dict.values():
                line_ids = product_data['line_ids']
                total_amount = product_data['total_amount']
                total_qty = product_data['total_qty']
                if total_qty > 0 or (total_qty < 0 and final):
                    invoiceable_line_ids.extend(line_ids)

            return self.env['sale.order.line'].browse(invoiceable_line_ids + down_payment_line_ids)
        else:
            return super(SaleOrder, self)._get_invoiceable_lines()

    def _create_invoices(self, grouped=False, final=False, date=None):
        """ Create invoice(s) for the given Sales Order(s).

        :param bool grouped: if True, invoices are grouped by SO id.
            If False, invoices are grouped by keys returned by :meth:`_get_invoice_grouping_keys`
        :param bool final: if True, refunds will be generated if necessary
        :param date: unused parameter
        :returns: created invoices
        :rtype: `account.move` recordset
        :raises: UserError if one of the orders has no invoiceable lines.
        """
        if not self.env['account.move'].check_access_rights('create', False):
            try:
                self.check_access_rights('write')
                self.check_access_rule('write')
            except AccessError:
                return self.env['account.move']

        # 1) Create invoices.
        invoice_vals_list = []
        invoice_item_sequence = 0  # Incremental sequencing to keep the lines order on the invoice.
        if self.enquiry_id:
            for order in self:
                order = order.with_company(order.company_id).with_context(lang=order.partner_invoice_id.lang)

                invoice_vals = order._prepare_invoice()
                invoiceable_lines = order._get_invoiceable_lines(final)
                invoice_line = []
                for i in invoiceable_lines:
                    for trns in i.transport_line_id:
                        name = False
                        count = 0
                        passenger_name = trns.customer_id.name
                        if trns.enquiry_id.enquiry_type == 'corporate':
                            passenger_name = trns.passenger_name.name
                        if trns.ticket_type in ['air', 'bus']:
                            if trns.mode_of_travel == 'one_way':
                                name = trns.location_id.code + ' to ' + trns.location_dest_id.code
                            else:
                                for travel in trns.travel_details:
                                    count += 1
                                    if count == 1:
                                        name = travel.src_loc_id.code + ' to ' + travel.dest_loc_id.code
                                    else:
                                        name += ' & ' + travel.src_loc_id.code + ' to ' + travel.dest_loc_id.code
                        else:
                            name = i.name
                        invoice_line.append({
                            'sale_line_id': i.id,
                            'name': '%s - %s' % (passenger_name, name),
                            'price_unit': trns.total_price
                        })
                if not any(not line.display_type for line in invoiceable_lines):
                    continue

                invoice_line_vals = []
                down_payment_section_added = False

                for line in invoiceable_lines:
                    if not down_payment_section_added and line.is_downpayment:
                        # Create a dedicated section for the down payments
                        # (put at the end of the invoiceable_lines)
                        invoice_line_vals.append(
                            Command.create(
                                order._prepare_down_payment_section_line(sequence=invoice_item_sequence)
                            ),
                        )
                        down_payment_section_added = True
                        invoice_item_sequence += 1
                    for inv_line in invoice_line:
                        if line.id == inv_line['sale_line_id']:
                            invoice_line_vals.append(
                                Command.create(
                                    line._prepare_invoice_line(sequence=invoice_item_sequence, name=inv_line['name'],
                                                               price_unit=inv_line['price_unit'])
                                ),
                            )
                    invoice_item_sequence += 1
                invoice_vals['invoice_line_ids'] += invoice_line_vals
                invoice_vals_list.append(invoice_vals)

            if not invoice_vals_list and self._context.get('raise_if_nothing_to_invoice', True):
                raise UserError(self._nothing_to_invoice_error_message())

            # 2) Manage 'grouped' parameter: group by (partner_id, currency_id).
            if not grouped:
                new_invoice_vals_list = []
                invoice_grouping_keys = self._get_invoice_grouping_keys()
                invoice_vals_list = sorted(
                    invoice_vals_list,
                    key=lambda x: [
                        x.get(grouping_key) for grouping_key in invoice_grouping_keys
                    ]
                )
                for _grouping_keys, invoices in groupby(invoice_vals_list,
                                                        key=lambda x: [x.get(grouping_key) for grouping_key in
                                                                       invoice_grouping_keys]):
                    origins = set()
                    payment_refs = set()
                    refs = set()
                    ref_invoice_vals = None
                    for invoice_vals in invoices:
                        if not ref_invoice_vals:
                            ref_invoice_vals = invoice_vals
                        else:
                            ref_invoice_vals['invoice_line_ids'] += invoice_vals['invoice_line_ids']
                        origins.add(invoice_vals['invoice_origin'])
                        payment_refs.add(invoice_vals['payment_reference'])
                        refs.add(invoice_vals['ref'])
                    ref_invoice_vals.update({
                        'ref': ', '.join(refs)[:2000],
                        'invoice_origin': ', '.join(origins),
                        'payment_reference': len(payment_refs) == 1 and payment_refs.pop() or False,
                    })
                    new_invoice_vals_list.append(ref_invoice_vals)
                invoice_vals_list = new_invoice_vals_list
            # 3) Create invoices.

            # As part of the invoice creation, we make sure the sequence of multiple SO do not interfere
            # in a single invoice. Example:
            # SO 1:
            # - Section A (sequence: 10)
            # - Product A (sequence: 11)
            # SO 2:
            # - Section B (sequence: 10)
            # - Product B (sequence: 11)
            #
            # If SO 1 & 2 are grouped in the same invoice, the result will be:
            # - Section A (sequence: 10)
            # - Section B (sequence: 10)
            # - Product A (sequence: 11)
            # - Product B (sequence: 11)
            #
            # Resequencing should be safe, however we resequence only if there are less invoices than
            # orders, meaning a grouping might have been done. This could also mean that only a part
            # of the selected SO are invoiceable, but resequencing in this case shouldn't be an issue.
            if len(invoice_vals_list) < len(self):
                SaleOrderLine = self.env['sale.order.line']
                for invoice in invoice_vals_list:
                    sequence = 1
                    for line in invoice['invoice_line_ids']:
                        line[2]['sequence'] = SaleOrderLine._get_invoice_line_sequence(new=sequence,
                                                                                       old=line[2]['sequence'])
                        sequence += 1

            # Manage the creation of invoices in sudo because a salesperson must be able to generate an invoice from a
            # sale order without "billing" access rights. However, he should not be able to create an invoice from scratch.
            moves = self.env['account.move'].sudo().with_context(default_move_type='out_invoice').create(
                invoice_vals_list)
            # 4) Some moves might actually be refunds: convert them if the total amount is negative
            # We do this after the moves have been created since we need taxes, etc. to know if the total
            # is actually negative or not
            if final:
                moves.sudo().filtered(lambda m: m.amount_total < 0).action_switch_invoice_into_refund_credit_note()
            for move in moves:
                move.message_post_with_view(
                    'mail.message_origin_link',
                    values={'self': move, 'origin': move.line_ids.sale_line_ids.order_id},
                    subtype_id=self.env['ir.model.data']._xmlid_to_res_id('mail.mt_note'))
            return moves
        else:
            return super(SaleOrder, self)._create_invoices()


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    flight_ticket_id = fields.Many2one('flight.ticket', string="Flight", help='Details of flight tickets', copy=False)
    bus_ticket_id = fields.Many2one('bus.ticket', string="Bus", help='Details of bus tickets', copy=False)
    vendor_id = fields.Many2one('res.partner', string="Vendor", help="Vendor")
    airline_prfd = fields.Many2one('airline', string='Airline Preferred')
    bus_prfd = fields.Many2one('bus.transporter', string='Bus Preferred')
    travel_discount = fields.Float(string="Discount Amount")
    rental_id = fields.Many2one('rental.order', string='Rental Order')
    rental_vehicle_type = fields.Selection(
        [("own", "Own Vehicle"), ("external", "External Vehicle")],
        string="Vehicle Type",
        default="own",
        tracking=True, help='Type Of vehicle')
    rental_vehicle_no = fields.Char('Vehicle Reg.')
    transport_line_id = fields.Many2one('transport.line', 'Addons')

    def _prepare_invoice_line(self, **optional_values):
        res = super(SaleOrderLine, self)._prepare_invoice_line(**optional_values)
        res['enquiry_id'] = self.order_id.enquiry_id.id
        res['flight_ticket_id'] = self.flight_ticket_id.id
        res['bus_ticket_id'] = self.bus_ticket_id.id
        res['rental_id'] = self.rental_id.id
        res['rental_vehicle_no'] = self.rental_vehicle_no
        return res

    @api.depends('purchase_line_ids.price_subtotal', 'purchase_line_ids.order_id.state')
    def _compute_purchase_price(self):
        res = super(SaleOrderLine, self)._compute_purchase_price()
        for rec in self:
            if rec.order_id.is_travel_tourism:
                if rec.purchase_line_ids.order_id.state in ['done', 'purchase']:
                    rec.purchase_price = rec.purchase_line_ids.price_subtotal
        return res

    def cancel_ticket(self):
        """Cancel
        """
        if self.flight_ticket_id:
            self.flight_ticket_id.action_cancel()
        if self.bus_ticket_id:
            self.bus_ticket_id.action_cancel()
        self._update_chatter()
        account = self.env['account.move'].create({
            'partner_id': self.order_id.partner_id.id,
            'move_type': 'out_refund',
            'invoice_line_ids': [(0, 0, {
                'product_id': self.product_id.id,
                'quantity': self.product_uom_qty,
                'price_unit': self.price_unit,
            })]
        })
        self.order_id.write({
            'cancel_ticket_ids': [(4, account.id)]
        })
        self.product_uom_qty = 0

    def _update_chatter(self, ):
        orders = self.order_id
        for order in orders:
            msg = "<li> %s: <br/>" % order.display_name
            msg += "<b>" + _("The ticket (%s)of price - %s is canceled by: %s" % (
                self.name, self.price_unit, self.env.user.name)) + "</b><ul>"

            msg += "</ul>"
            self.order_id.message_post(body=msg, message_type='comment')

    @api.onchange('price_unit', 'travel_discount')
    def _get_discount_amt(self):
        """Getting the discount"""
        for rec in self:
            price_unit = rec.price_unit
            discount = rec.travel_discount
            rec.discount = (discount * price_unit) / 100
