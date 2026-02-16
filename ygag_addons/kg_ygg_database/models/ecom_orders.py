from odoo import api, fields, models, _

from odoo.exceptions import UserError

from ..services.core.utils import chunks


class EcomOrders(models.Model):
    _name = 'ecom.orders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'ECOM Orders'
    _order = 'id desc'
    _rec_name = 'number'

    name = fields.Char("Name", default="New", required=True, readonly=True)
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    db_name = fields.Char("Database Name")
    number = fields.Integer("Order ID", index=True)
    total_incl_tax = fields.Float("Total Incl Tax")
    total_excl_tax = fields.Float("Total Excl Tax")
    shipping_incl_tax = fields.Float("Shipping Incl Tax")
    shipping_excl_tax = fields.Float("Shipping Excl Tax")
    shipping_method = fields.Char("Shipping Method")
    shipping_code = fields.Char("Shipping Code")
    status = fields.Selection(
        [
            ("Pending", "Pending"),
            ("Aborted", "Aborted"),
            ("Completed", "Completed"),
            ("Payment Failed", "Payment Failed"),
            ("Cancelled", "Cancelled"),
            ("Expired", "Expired"),
            ("Rejected", "Rejected")
        ],
        string="Status",
        default="Pending",
        copy=False
    )
    guest_email = fields.Char("Guest Email")
    date_placed = fields.Datetime("Date Placed")
    is_visited = fields.Boolean("Is Visited")
    order_reference = fields.Char("Order Reference")
    owner = fields.Char("Owner")
    region_id = fields.Many2one('ygg.country', string="Region")
    total_base_amount = fields.Float("Total base Amount")
    total_base_amount_in_gateway_currency = fields.Float("Total Base Amount")
    total_extra_charge = fields.Float("Total Extra Charge")
    total_extra_charge_in_gateway_currency = fields.Float(
        "Total Extra Charge In Gateway Currency"
    )
    total_incl_tax_in_gateway_currency = fields.Float(
        "Total Incl Tax In Gateway Currency"
    )
    total_tax_amount = fields.Float("Total Tax Amount")
    total_tax_in_gateway_currency = fields.Float("Total Tax")
    user_email = fields.Char("User Email")
    date_updated = fields.Datetime("Date Updated")
    user_name = fields.Char("User Name")
    user_phone = fields.Char("User Phone")
    process_fee = fields.Float("Process Fee")
    quantity = fields.Float("Quantity")
    conversion_rate_gateway_currency = fields.Float("Conversion Rate")
    line_ids = fields.One2many('ecom.orders.line', 'ecom_order_id', copy=True, ondelete="cascade")
    payment_gateway_id = fields.Many2one('payment.gateway', string='GGPayment Gateway')
    ecom_payment_gateway_id = fields.Many2one('ecom.payment.gateway', string='Payment Gateway')
    transaction_id = fields.Char('Transaction ID')
    is_journal_created = fields.Boolean('Is Journal', copy=False)
    payment_generated = fields.Boolean('Payment Generated', copy=False)
    move_ids = fields.Many2many('account.move', copy=False)
    payment_details_ids = fields.One2many('gift.order.payment', 'ecom_order_id', copy=False)
    currency_id = fields.Many2one('res.currency', string='Order Currency')
    company_id = fields.Many2one(
        "res.company", related="ecom_payment_gateway_id.company_id", string="Company"
    )
    gateway_currency_id = fields.Many2one('res.currency', string='Gateway Currency')
    sales_type = fields.Selection(
        [
            ("normal", "Normal"),
            ("white", "White Label")
        ],
        string="Sales Type",
        default="normal"
    )
    select_order = fields.Boolean('Select', default=True)
    order_status = fields.Selection(
        [
            ("unaccounted", "Unaccounted"),
            ("draft", "Draft"),
            ("partial", "Partially Accounted"),
            ("accounted", "Accounted"),
            ("paid", "Paid")
        ],
        string="Order Status",
        default="unaccounted",
        compute="_compute_order_status",
        store=True
    )

    sold_on = fields.Date(string="Sold On", tracking=True)
    picking_id = fields.Many2one("stock.picking", string="Pickings", copy=False)
    return_picking_id = fields.Many2one("stock.picking", string="Return Picking", copy=False)
    receivable_amount = fields.Float('Receivable Amount', related="ecom_payment_gateway_id.receivable_amount")
    ecom_gifts_ids = fields.Many2many('ecom.gifts', compute="compute_gifts")

    @api.depends('line_ids', 'line_ids.line_reference')
    def compute_gifts(self):
        for rec in self:
            rec.ecom_gifts_ids = [(6, 0, rec.line_ids.mapped('ecom_gifts_ids').ids)]

    def action_view_gifts(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gifts',
            'view_mode': 'tree,form',
            'res_model': 'ecom.gifts',
            'domain': [('id', 'in', self.ecom_gifts_ids.ids)],
            'context': "{'create': False}"
        }

    def action_view_ret_picking(self):
        action = self.env.ref('stock.action_picking_tree_all').sudo().read()[0]
        form_view = [(self.env.ref('stock.view_picking_form').sudo().id, 'form')]
        if 'views' in action:
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
        else:
            action['views'] = form_view
        action['res_id'] = self.return_picking_id.sudo().id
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
            for line in rec.line_ids:
                self.env['stock.move'].sudo().create({
                    'name': line.product_id.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.quantity,
                    'quantity_done': line.quantity,
                    'picking_id': out_picking.id,
                    'picking_type_id': out_pick.sudo().id,
                    'location_id': out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.picking_id = out_picking.id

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
            for line in rec.line_ids:
                self.env['stock.move'].sudo().create({
                    'name': line.product_id.name,
                    'product_id': line.product_id.id,
                    'product_uom_qty': line.quantity,
                    'quantity_done': line.quantity,
                    'picking_id': out_picking.id,
                    'picking_type_id': ret_out_pick.sudo().id,
                    'location_id': ret_out_pick.sudo().default_location_src_id.id,
                    'location_dest_id': ret_out_pick.sudo().default_location_dest_id.id,
                })
            out_picking.action_confirm()
            out_picking.button_validate()

            rec.return_picking_id = out_picking.id

    @api.depends("move_ids", "move_ids.state", "payment_generated")
    def _compute_order_status(self):
        for rec in self:
            if rec.payment_generated and all(
                m.state in ["posted", "cancel"] for m in rec.move_ids):
                rec.order_status = "paid"
            elif not rec.move_ids or all(m.state == "cancel" for m in rec.move_ids):
                rec.order_status = "unaccounted"
            elif all(m.state in ["draft", "cancel"] for m in rec.move_ids):
                rec.order_status = "draft"
            elif all(m.state in ["posted", "cancel"] for m in rec.move_ids):
                rec.order_status = "accounted"
            else:
                rec.order_status = "partial"

    def action_done(self):
        self.status = 'Completed'

    def action_reset(self):
        if not self.move_ids or any(m.state == "posted" for m in self.move_ids):
            raise UserError(_("You cannot reset posted order"))

        self.move_ids.button_draft()
        self.move_ids.button_cancel()
        # self.create_return()
        self.write(
            {'is_journal_created': False, 'payment_generated': False, "move_ids": False}
        )

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('ecom.orders') or _('New')
        res = super(EcomOrders, self).create(vals)
        return res

    def create_entry_tree(self):
        active_ids = self.env.context.get('active_ids')
        orders = self.env['ecom.orders'].browse(active_ids)
        for chunk in chunks(orders, 100):
            for order in chunk:
                order.action_confirm(order=order)

    def action_post_entries(self):
        ygg_so = self.env['ecom.orders'].browse(self.env.context['active_ids'])
        for rec in ygg_so:
            rec.move_ids.filtered(lambda x: x.state != 'cancel').action_post()

    def get_converted_amount(self, amount, from_currency, to_currency):
        """
        Convert the amount to the given currency.
        """
        ygg_currency = self.env["ygg.exchange.rate"]
        exchange_rate = ygg_currency.get_ygg_exchange_rate(from_currency, to_currency)
        return amount * exchange_rate

    @staticmethod
    def _create_move_line(**kwargs):
        decimal_places = 2
        return (
            0,
            0,
            dict(
                name=kwargs.get("name"),
                account_id=kwargs.get("account_id"),
                partner_id=kwargs.get("partner_id"),
                currency_id=kwargs.get("currency_id"),
                debit=round(kwargs.get("debit"), decimal_places),
                credit=round(kwargs.get("credit"), decimal_places),
                amount_currency=round(kwargs.get("amount_currency"), decimal_places),
            ),
        )


    def action_confirm(self, order=None):
        """
        TODO: Split and Refactor the function.
        """
        order = order if order else self
        if order.move_ids:
            raise UserError(_("An entry already exists for this record."))

        total_incl_tax = self.get_converted_amount(
            amount=order.total_incl_tax,
            from_currency=order.currency_id.id,
            to_currency=self.env.company.currency_id.id
        )
        total_tax_amount = self.get_converted_amount(
            amount=order.total_tax_amount,
            from_currency=order.currency_id.id,
            to_currency=self.env.company.currency_id.id
        )
        total_extra_charge = self.get_converted_amount(
            amount=order.total_extra_charge,
            from_currency=order.currency_id.id,
            to_currency=self.env.company.currency_id.id,
        )
        deferred_receivable = self.env.company.ecom_deferred_receivable_id.id
        sales_journal_id = self.env.company.ecom_sales_journal_id.id
        revenue_processing_fee_ac_id = self.env.company.ecom_revenue_processing_fee_account_id.id
        normal_gift_sale_acc_id = self.env.company.normal_gift_sale_acc_id.id

        total_point = 0
        if order.ecom_payment_gateway_id.amount_by_point:
            total_point = self.get_converted_amount(
                amount=order.ecom_payment_gateway_id.amount_by_point,
                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                to_currency=self.env.company.currency_id.id,
            )

        total_card = 0
        if order.ecom_payment_gateway_id.amount_by_card:
            total_card = self.get_converted_amount(
                amount=order.ecom_payment_gateway_id.amount_by_card,
                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                to_currency=self.env.company.currency_id.id,
            )

        total_amount = 0
        if order.ecom_payment_gateway_id.amount:
            total_amount = self.get_converted_amount(
                amount=order.ecom_payment_gateway_id.amount,
                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                to_currency=self.env.company.currency_id.id,
            )

        if not deferred_receivable:
            raise UserError(_("Missing deferred receivable account!"))

        if not order.ecom_payment_gateway_id:
            raise UserError(_("Missing payment gateway!"))

        if not order.ecom_payment_gateway_id.payment_method_id:
            raise UserError(
                _("Missing payment gateway method in payment gateway!"))

        vals = []

        if total_point:
            if not order.ecom_payment_gateway_id.payment_method_id.points_partner_id:
                raise UserError(
                    _(
                        "Missing points settlement party in payment "
                        "gateway method of payment gateway!"
                    )
                )
            if not order.ecom_payment_gateway_id.payment_method_id.points_partner_id.ecom_checkout_account_id:
                raise UserError(
                    _(
                        "Missing checkout account for points settlement party in "
                        "payment gateway method of payment gateway!"
                    )
                )
            vals.extend(
                [
                    self._create_move_line(
                        credit=0.0,
                        debit=total_point,
                        currency_id=order.currency_id.id,
                        name="Receivable from Checkout",
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .points_partner_id.id
                        ),
                        account_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .points_partner_id.ecom_checkout_account_id.id
                        ),
                        amount_currency=self.get_converted_amount(
                            amount=order.ecom_payment_gateway_id.amount_by_point,
                            from_currency=order.ecom_payment_gateway_id.currency_id.id,
                            to_currency=order.currency_id.id
                        )
                    ),
                    self._create_move_line(
                        debit=0.0,
                        credit=total_point,
                        name="Deferred Receivable",
                        currency_id=order.currency_id.id,
                        account_id=int(deferred_receivable),
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .points_partner_id.id,
                        ),
                        amount_currency =-1 * (
                            self.get_converted_amount(
                                amount=order.ecom_payment_gateway_id.amount_by_point,
                                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                                to_currency=order.currency_id.id
                            )
                        ),
                    )
                ]
            )
        if total_card:
            if not order.ecom_payment_gateway_id.partner_id:
                raise UserError(
                    _(
                        "Missing amount settlement party in payment gateway method "
                        "of payment gateway!"
                    )
                )
            if not order.ecom_payment_gateway_id.partner_id.ecom_checkout_account_id:
                raise UserError(
                    _(
                        "Missing checkout account for amounts settlement party in "
                        "payment gateway method of payment gateway!"
                    )
                )
            vals.extend(
                [
                    self._create_move_line(
                        credit=0.0,
                        debit=total_card,
                        currency_id=order.currency_id.id,
                        name="Receivable from Checkout",
                        account_id=(
                            order.ecom_payment_gateway_id.partner_id
                            .ecom_checkout_account_id.id
                        ),
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .partner_id.id,
                        ),
                        amount_currency=self.get_converted_amount(
                            amount=order.ecom_payment_gateway_id.amount_by_card,
                            from_currency=order.ecom_payment_gateway_id.currency_id.id,
                            to_currency=order.currency_id.id
                        )
                    ),
                    self._create_move_line(
                        debit=0.0,
                        credit=total_card,
                        name="Deferred Receivable",
                        currency_id=order.currency_id.id,
                        account_id=int(deferred_receivable),
                        amount_currency=-1 * self.get_converted_amount(
                            amount=order.ecom_payment_gateway_id.amount_by_card,
                            from_currency=order.ecom_payment_gateway_id.currency_id.id,
                            to_currency=order.currency_id.id
                        ),
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .partner_id.id
                        ),
                    )
                ]
            )
        if not total_point and not total_card:
            vals.extend(
                [
                    self._create_move_line(
                        credit=0.0,
                        debit=total_incl_tax,
                        currency_id=order.currency_id.id,
                        name="Receivable from Checkout",
                        amount_currency=(
                            self.get_converted_amount(
                                amount=order.ecom_payment_gateway_id.amount,
                                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                                to_currency=order.currency_id.id
                            )
                        ),
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .partner_id.id
                        ),
                        account_id=(
                            order.ecom_payment_gateway_id.partner_id
                            .ecom_checkout_account_id.id
                        )
                    ),
                    self._create_move_line(
                        debit=0.0,
                        credit=total_incl_tax,
                        name="Deferred Receivable",
                        currency_id=order.currency_id.id,
                        account_id=int(deferred_receivable),
                        partner_id=(
                            order.ecom_payment_gateway_id.payment_method_id.id
                        ),
                        amount_currency=-1 * (
                            self.get_converted_amount(
                                amount=order.ecom_payment_gateway_id.amount,
                                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                                to_currency=order.currency_id.id,
                            )
                        )
                    )
                ]
            )
        if not sales_journal_id:
            raise UserError(
                _("Please configure ECOM sales journal in configuration settings!"))

        move_1 = self.env['account.move'].create({
            'move_type': 'entry',
            'is_ygg_entry': True,
            'ecom_order_ids': [(6, 0, order.ids)],
            'ref': order.name + "[Recording of receivable on the basis of payment report]",
            'journal_id': sales_journal_id,
            'date': order.date_placed.date(),
            'line_ids': vals,
        })
        order.move_ids |= move_1
        vat_out_ac_id = order.ecom_payment_gateway_id.partner_id.payment_vat_output_ac.id

        if not order.currency_id:
            raise UserError(
                _(
                    "Looks like the order currency is missing. Please check and try again."
                )
            )
        else:
            values = []
            if total_point:
                if not order.ecom_payment_gateway_id.payment_method_id.points_partner_id.normal_gift_adv_acc_id:
                    raise UserError(
                        _("Please configure Normal gift advance account in points settlement party!"))
                values.append(
                    self._create_move_line(
                        credit=0.0,
                        debit=total_point,
                        currency_id=order.currency_id.id,
                        partner_id=(
                            order.ecom_payment_gateway_id
                            .payment_method_id.points_partner_id.id
                        ),
                        account_id=(
                            order.ecom_payment_gateway_id.payment_method_id
                            .points_partner_id.normal_gift_adv_acc_id.id
                        ),
                        name="Advance from Checkout - Normal Gift",
                        amount_currency=(
                            self.get_converted_amount(
                                amount=order.ecom_payment_gateway_id.amount_by_point,
                                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                                to_currency=order.currency_id.id,
                            )
                        )
                    )
                )
            if total_card:
                if not order.ecom_payment_gateway_id.partner_id.normal_gift_adv_acc_id:
                    raise UserError(
                        _(
                            "Please configure Normal gift advance account in "
                            "amounts settlement party!"
                        )
                    )
                values.append(
                    self._create_move_line(
                        credit=0.0,
                        debit=total_card,
                        currency_id=order.currency_id.id,
                        name="Advance from Checkout - Normal Gift",
                        partner_id=order.ecom_payment_gateway_id.partner_id.id,
                        amount_currency=self.get_converted_amount(
                            amount=order.ecom_payment_gateway_id.amount_by_card,
                            from_currency=order.ecom_payment_gateway_id.currency_id.id,
                            to_currency=order.currency_id.id
                        ),
                        account_id=(
                            order.ecom_payment_gateway_id.partner_id
                            .normal_gift_adv_acc_id.id
                        ),
                    )
                )

            if not total_card and not total_point:
                values.append(
                    self._create_move_line(
                        credit=0.0,
                        debit=total_amount,
                        currency_id=order.currency_id.id,
                        name="Advance from Checkout - Normal Gift",
                        amount_currency=self.get_converted_amount(
                            amount=order.ecom_payment_gateway_id.amount,
                            from_currency=order.ecom_payment_gateway_id.currency_id.id,
                            to_currency=order.currency_id.id,
                        ),
                        partner_id=order.ecom_payment_gateway_id.partner_id.id,
                        account_id=(
                            order.ecom_payment_gateway_id.partner_id
                            .normal_gift_adv_acc_id.id
                        )
                    )
                )
            if total_extra_charge:
                if not revenue_processing_fee_ac_id:
                    raise UserError(
                        _(
                            "Please configure ECOM revenue processing account in "
                            "configuration settings!"
                        )
                    )
                if not vat_out_ac_id:
                    raise UserError(
                        _(
                            "Please configure VAT output account in amounts "
                            "settlement party!"
                        )
                    )
                values.append(
                    self._create_move_line(
                        debit=0.0,
                        credit=total_extra_charge,
                        name="Revenue - Processing Fee",
                        currency_id=order.currency_id.id,
                        amount_currency=-1 * order.total_extra_charge,
                        account_id=int(revenue_processing_fee_ac_id),
                        partner_id=order.ecom_payment_gateway_id.partner_id.id
                    )
                )

            if total_tax_amount:
                values.append(
                    self._create_move_line(
                        debit=0.0,
                        name="VAT Output",
                        credit=total_tax_amount,
                        currency_id=order.currency_id.id,
                        account_id=int(vat_out_ac_id),
                        amount_currency=-1 * order.total_tax_amount,
                        partner_id=order.ecom_payment_gateway_id.partner_id.id
                    )
                )
            if not normal_gift_sale_acc_id:
                raise UserError(
                        _("Please configure normal gift sale account in configuration settings!"))

            amount_in_currency = self.get_converted_amount(
                amount=order.ecom_payment_gateway_id.amount,
                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                to_currency=order.currency_id.id
            ) - (order.total_tax_amount + order.total_extra_charge)
            values.append(
                self._create_move_line(
                    debit=0.0,
                    name="Normal Gift Sale",
                    currency_id=order.currency_id.id,
                    account_id=int(normal_gift_sale_acc_id),
                    amount_currency=-1 * amount_in_currency,
                    partner_id=order.ecom_payment_gateway_id.partner_id.id,
                    credit=(
                        round(total_amount, 2) -
                        (round(total_tax_amount, 2) + round(total_extra_charge, 2))
                    ),
                )
            )
            if not sales_journal_id:
                raise UserError(
                        _("Please configure ECOM sales journal in configuration settings!"))
            # entry4
            move_3 = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ecom_order_ids': [(6, 0, order.ids)],
                'ref': order.name + "[Recording of sales]",
                'journal_id': int(sales_journal_id),
                'date': order.date_placed.date(),
                'line_ids': values
            })

            order.move_ids |= move_3
            if not self.env.company.ecom_cost_sale_acc_id:
                raise UserError(
                        _("Please configure ECOM cost of sales account in configuration settings!"))
            # move_3.action_post() #manual posting

            converted_amount = self.get_converted_amount(
                amount=order.ecom_payment_gateway_id.amount,
                from_currency=order.ecom_payment_gateway_id.currency_id.id,
                to_currency=order.currency_id.id,
            ) - (order.total_tax_amount + order.total_extra_charge)

            val2 = [
                self._create_move_line(
                    credit=0.0,
                    name="Normal-Cost of Sale",
                    currency_id=order.currency_id.id,
                    amount_currency=converted_amount,
                    partner_id=order.ecom_payment_gateway_id.partner_id.id,
                    account_id=self.env.company.ecom_cost_sale_acc_id.id,
                    debit=total_amount - (total_tax_amount + total_extra_charge),
                )
            ]
            if not order.currency_id.payable_clearing_acc_id:
                raise UserError(
                    _(
                        'Missing payable clearing account in %s currency!'
                        % order.currency_id.symbol
                    )
                )

            val2.append(
                self._create_move_line(
                    debit=0.0,
                    name="Control Vendor",
                    currency_id=order.currency_id.id,
                    amount_currency=-1 * converted_amount,
                    partner_id=order.ecom_payment_gateway_id.partner_id.id,
                    account_id=order.currency_id.payable_clearing_acc_id.id,
                    credit=total_amount - (total_tax_amount + total_extra_charge),
                )
            )

            move_4 = self.env['account.move'].create({
                'move_type': 'entry',
                'ecom_order_ids': [(6, 0, order.ids)],
                # 'is_ygg_entry': True,
                'ref': order.name + "[Recording of Cost]",
                'journal_id': int(sales_journal_id),
                'date': order.date_placed.date(),
                'line_ids': val2
            })
            # move_4.action_post() #manual posting
            order.move_ids |= move_4
        order.is_journal_created = True
        # order.create_picking()
        # order.return_picking_id = False

    def action_view_journal_entries(self):
        tree_id = self.env.ref('kg_ygg_database.view_ygg_invoice_tree').id
        form_id = self.env.ref('account.view_move_form').id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': "{'create': False}",
            'views': [(tree_id, 'tree'), (form_id, 'form')],
        }

    def action_view_payments(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Payment Details',
            'view_mode': 'tree,form',
            'res_model': 'gift.order.payment',
            'domain': [('id', 'in', self.payment_details_ids.ids)],
            'context': "{'create': False}"
        }


class EcomOrdersLine(models.Model):
    _name = 'ecom.orders.line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'ECOM Order Line'
    _order = 'id desc'

    name = fields.Char("Name", default="New", required=True, readonly=True)
    ecom_order_id = fields.Many2one('ecom.orders')
    ygg_record_id = fields.Integer("YGG Record ID", index=True, copy=False)
    db_name = fields.Char("Database Name")
    partner_name = fields.Char("Partner Name")
    quantity = fields.Float("Quantity")
    line_price_incl_tax = fields.Float("Price Incl Tax")
    line_price_excl_tax = fields.Float("Price Excl Tax")
    line_price_before_discounts_incl_tax = fields.Float("Discount Incl Tax")
    line_price_before_discounts_excl_tax = fields.Float("Discount Excl Tax")
    unit_price_incl_tax = fields.Float("Price Incl Tax")
    unit_price_excl_tax = fields.Float("Price Excl Tax")
    status = fields.Char("Status")
    order_id = fields.Integer("Order ID")
    partner_id = fields.Many2one('res.partner', string="Partner", domain="[('customer_rank', '>', 0)]")
    retailer_id = fields.Many2one('res.partner', string="Retailer", domain="[('supplier_rank', '>', 0)]")
    product_id = fields.Many2one('product.product', string="Product")
    created_on = fields.Datetime('Date Added')
    line_reference = fields.Char("Line Reference")
    modified_on = fields.Datetime("Modified On")
    comm_calculated = fields.Boolean(default=False, copy=False)
    quantity_detail_ids = fields.One2many('gift.quantity.details', 'ecom_order_line_id', copy=False)
    currency_id = fields.Many2one('res.currency', string='Currency', related="ecom_order_id.currency_id")
    company_id = fields.Many2one('res.company', string='Company', related="ecom_order_id.company_id")
    ecom_gifts_ids = fields.Many2many('ecom.gifts', compute="compute_gifts")


    @api.onchange('product_id')
    def _onchange_product(self):
        self.retailer_id = self.product_id.retailer_id.id

    @api.depends('line_reference')
    def compute_gifts(self):
        for rec in self:
            if rec.order_id:
                ecom_gifts = self.env['ecom.gifts'].search([('line_reference', '=', rec.line_reference)]).filtered(lambda x: not x.product_id.is_generic)
                gifts_ids = ecom_gifts.ids
                if ecom_gifts:
                    spend_logs = self.env['ecom.spend.log.entry'].search([('root_id', 'in', ecom_gifts.ids)])
                    child_gifts = spend_logs.mapped('child_id').filtered(lambda x: x.status != 'utilised' and not x.product_id.is_generic)
                    parent_gifts = spend_logs.mapped('child_id').filtered(lambda x: x.status != 'utilised' and not x.product_id.is_generic)
                    gifts = child_gifts.ids + parent_gifts.ids
                    gifts_ids = gifts if gifts else gifts_ids
                rec.ecom_gifts_ids = [(6, 0, gifts_ids)]
                rec.ecom_gifts_ids.write({'order_id': rec.ecom_order_id.number})
            else:
                rec.ecom_gifts_ids = False

    def action_view_qty_details(self):
        if len(self.quantity_detail_ids) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Quantity Details',
                'view_mode': 'form',
                'res_model': 'gift.quantity.details',
                'context': "{'create': False}",
                'target': 'new',
                'res_id': self.quantity_detail_ids.id
            }
        else:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Quantity Details',
                'view_mode': 'form',
                'res_model': 'gift.quantity.details',
                'domain': [('id', 'in', self.quantity_detail_ids.ids)],
                'context': "{'create': False}",
            }


class GiftOrderPayment(models.Model):
    _name = 'gift.order.payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Gift Order Payment'
    _order = 'id desc'

    name = fields.Char("Name")
    ecom_order_id = fields.Many2one('ecom.orders')
    ygg_record_id = fields.Integer("YGG Record ID", index=True, copy=False)
    db_name = fields.Char("Database Name")
    payment_method = fields.Char("Payment Method")
    processing_fee = fields.Float("Processing Fee")
    paid_amount = fields.Float("Paid Amount")
    order_id = fields.Integer("Order ID")
    gateway_charge = fields.Float("Gateway Charge")
    settlement_entity = fields.Char("Settlement Entity")
    payment_status = fields.Selection([('paid', 'Paid'),
                                       ('cancelled', 'Cancelled'),
                                       ('rejected', 'Rejected'),
                                       ('declined', 'Declined'),
                                       ('failed', 'Failed'),
                                       ('expired', 'Expired')], string="Payment Status")
    move_ids = fields.Many2many('account.move', copy=False)
    is_journal_created = fields.Boolean('Is Journal', copy=False)
    currency_id = fields.Many2one('res.currency', string='Currency')

    def action_view_journal_entries(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Journal Entries',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.move_ids.ids)],
            'context': "{'create': False}"
        }

    def action_create_entry(self):
        for i in self:
            paid_amount = i.currency_id.with_context(sell_rate=True)._convert(
                i.paid_amount, self.env.company.currency_id, self.env.company, i.date_placed.date())
            payment_gateway_fees = i.currency_id.with_context(sell_rate=True)._convert(
                i.gateway_charge, self.env.company.currency_id, self.env.company, i.date_placed.date())
            total_tax_amount = i.currency_id.with_context(sell_rate=True)._convert(
                i.ecom_order_id.total_tax_amount, self.env.company.currency_id, self.env.company, i.date_placed.date())

            # entry2
            payment_journal = i.ecom_order_id.ecom_payment_gateway_id.journal_id if i.ecom_order_id.ecom_payment_gateway_id.journal_id else i.ecom_order_id.ecom_payment_gateway_id.partner_id.journal_id
            payment_gateway_fees_ac_id = i.ecom_order_id.ecom_payment_gateway_id.gateway_fee_ac_id if i.ecom_order_id.ecom_payment_gateway_id.gateway_fee_ac_id else i.ecom_order_id.ecom_payment_gateway_id.partner_id.gateway_fee_ac_id
            vat_in_ac_id = i.ecom_order_id.ecom_payment_gateway_id.partner_id.payment_vat_input_ac.id

            move = self.env['account.move'].create({
                'move_type': 'entry',
                'is_ygg_entry': True,
                'ecom_order_ids': [(6, 0, i.ecom_order_id.ids)],
                'ref': i.ecom_order_id.name + "[Payment received in the bank]",
                'journal_id': payment_journal.id,
                'inv_total': paid_amount,
                'date': i.date_placed.date(),
                'line_ids': [
                    (0, 0, {
                        'name': 'Bank',
                        'account_id': int(payment_journal.default_account_id.id),
                        'partner_id': i.ecom_order_id.ecom_payment_gateway_id.partner_id.id,
                        'debit': paid_amount - (payment_gateway_fees + total_tax_amount),
                        'credit': 0.0
                    }),
                    (0, 0, {
                        'name': 'Payment Gateway fees',
                        'account_id': int(payment_gateway_fees_ac_id.id),
                        'partner_id': i.ecom_order_id.ecom_payment_gateway_id.partner_id.id,
                        'debit': payment_gateway_fees,
                        'credit': 0.0,
                    }),
                    (0, 0, {
                        'name': 'VAT Input',
                        'account_id': int(vat_in_ac_id),
                        'partner_id': i.ecom_order_id.ecom_payment_gateway_id.partner_id.id,
                        'debit': total_tax_amount,
                        'credit': 0.0
                    }),

                    (0, 0, {
                        'name': 'Receivable from Checkout',
                        'account_id': int(i.ecom_order_id.ecom_payment_gateway_id.ecom_checkout_account_id.id if i.ecom_order_id.ecom_payment_gateway_id.ecom_checkout_account_id else i.ecom_order_id.ecom_payment_gateway_id.partner_id.ecom_checkout_account_id.id),
                        'partner_id': i.ecom_order_id.ecom_payment_gateway_id.partner_id.id,
                        'debit': 0.00,
                        'credit': paid_amount
                    }),
                ]
            })
            # move.action_post() #manual posting
            i.move_ids |= move

            if i.currency_id != self.env.company.currency_id:
                paid_amount = i.paid_amount
                payment_gateway_fees = i.ecom_order_id.ecom_payment_gateway_id.payment_gateway_fees
                total_tax_amount = i.ecom_order_id.total_tax_amount

                company = self.env['res.company'].sudo().search([]).filtered(lambda x: x.country_id.id == i.ecom_order_id.region_id.country_id.id)[0]
                # inter-company
                payment_journal = company.sudo().partner_id.journal_id if company.sudo().partner_id.journal_id else company.sudo().partner_id.partner_id.journal_id
                payment_gateway_fees_ac_id = company.sudo().partner_id.gateway_fee_ac_id if company.sudo().partner_id.gateway_fee_ac_id else company.sudo().partner_id.partner_id.gateway_fee_ac_id
                vat_in_ac_id = company.sudo().partner_id.partner_id.payment_vat_input_ac.id

                int_move = self.env['account.move'].sudo().with_context(
                default_company_id=company.id).with_company(company).create({
                    'move_type': 'entry',
                    'ref': i.name + "[Payment received in the bank]",
                    'journal_id': payment_journal.id,
                    'ecom_order_ids': [(6, 0, i.ecom_order_id.ids)],
                    'date': i.date_placed.date(),
                    'line_ids': [
                        (0, 0, {
                            'name': 'Bank',
                            'account_id': int(payment_journal.default_account_id.id),
                            'partner_id': company.sudo().partner_id.partner_id.id,
                            'debit': paid_amount - (payment_gateway_fees + total_tax_amount),
                            'credit': 0.0,
                            'currency_id': company.currency_id.id,
                        }),
                        (0, 0, {
                            'name': 'Payment Gateway fees',
                            'account_id': int(payment_gateway_fees_ac_id.id),
                            'partner_id': company.sudo().partner_id.partner_id.id,
                            'currency_id': company.currency_id.id,
                            'debit': payment_gateway_fees,
                            'credit': 0.0,
                        }),
                        (0, 0, {
                            'name': 'VAT Input',
                            'account_id': int(vat_in_ac_id),
                            'partner_id': company.sudo().partner_id.partner_id.id,
                            'currency_id': company.currency_id.id,
                            'debit': total_tax_amount,
                            'credit': 0.0
                        }),

                        (0, 0, {
                            'name': 'Receivable from Checkout',
                            'account_id': int(
                                company.sudo().partner_id.ecom_checkout_account_id.id if company.sudo().partner_id.ecom_checkout_account_id else company.sudo().partner_id.partner_id.ecom_checkout_account_id.id),
                            'partner_id': company.sudo().partner_id.partner_id.id,
                            'currency_id': company.currency_id.id,
                            'debit': 0.00,
                            'credit': paid_amount
                        }),
                    ]
                })
                # int_move.action_post() #manual posting

            i.is_journal_created = True


class GiftQuantityDetails(models.Model):
    _name = 'gift.quantity.details'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Gift Quantity Details'
    _order = 'id desc'

    ecom_order_line_id = fields.Many2one('ecom.orders.line')
    ygg_record_id = fields.Integer("YGG Record ID", index=True, copy=False)
    db_name = fields.Char("Database Name")
    line_id = fields.Integer("Line ID")
    denomination_in_cart_currency = fields.Float("Denomination in Cart Currency")
    denomination_in_denomination_currency = fields.Float("Denomination in Denomination Currency")
    denomination_in_reporting_currency = fields.Float("Denomination in Reporting Currency")
    extra_charge_in_cart_currency = fields.Float("Extra Charge in Cart Currency")
    extra_charge_in_denomination_currency = fields.Float("Extra Charge in Denomination Currency")
    extra_charge_in_reporting_currency = fields.Float("Extra Charge in Reporting Currency")
    price_in_cart_currency = fields.Float("Price in Cart Currency")
    price_in_denomination_currency = fields.Float("Price in Denomination Currency")
    price_in_reporting_currency = fields.Float("Price in Reporting Currency")
    tax_rate_in_cart_currency = fields.Float("Tax Rate in Cart Currency")
    tax_rate_in_denomination_currency = fields.Float("Tax Rate in Denomination Currency")
    tax_rate_in_reporting_currency = fields.Float("Tax Rate in Reporting Currency")
    conversion_rate = fields.Float("Conversion Rate")
    conversion_rate_cart_currency = fields.Float("Conversion Rate in cart Currency")
    payment_gateway_charge = fields.Float("Payment Gateway Charge")
    extra_charge_in_denomination_currency_before_pay = fields.Float("Extra Charge in Denomination Currency Before Pay")
    price_in_denomination_currency_before_pay = fields.Float("Price in Denomination Currency Before Pay")
    tax_rate_in_denomination_currency_before_pay = fields.Float("Tax rate in Denomination Currency Before Pay")
    delivery_method = fields.Char("Delivery Method")
    currency_id = fields.Many2one('res.currency', string='Reporting Currency')
