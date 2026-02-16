import logging
from collections import defaultdict

from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.osv.expression import AND, OR
from odoo.tools import str2bool, float_is_zero

_logger = logging.getLogger(__name__)

class PosConfig(models.Model):
    """Inherits 'pos.config' and adds new field"""
    _inherit = "pos.config"

    map_accounts = fields.Boolean("Map Product Category and Account")
    product_account_ids = fields.One2many('product.account.mapping', 'pos_config', "Product Account Mapping")

    def get_product_income_account(self,product):
        for rec in self:
            income_account = False
            for line in rec.product_account_ids:
                if product.categ_id in line.categ_ids:
                    income_account = line.account_id
            if income_account:
                return income_account
            else:
                return False

class POSAccount(models.Model):
    _name = 'product.account.mapping'

    pos_config = fields.Many2one('pos.config')
    account_id = fields.Many2one('account.account', 'Account to be used')
    categ_ids = fields.Many2many('product.category', string='Product Category')

class KGPosSession(models.Model):
    _inherit = 'pos.session'

    cashier_id = fields.Many2one('hr.employee','Cashier')

    def _product_pricelist_item_fields(self):
        fields = super()._product_pricelist_item_fields()
        fields.append('pos_category_id')
        return fields

    # def _loader_params_pos_category(self):
    #     domain = []
    #     pricelist = self.config_id.pricelist_id
    #
    #     if pricelist:
    #         # Get all categories linked to pricelist items
    #         pricelist_categ_ids = self.env['product.pricelist.item'].search([
    #             ('pricelist_id', '=', pricelist.id),
    #             ('applied_on', '=', '2_product_category'),
    #             ('pos_category_id', '!=', False),
    #         ]).mapped('pos_category_id.id')
    #
    #         if pricelist_categ_ids:
    #             domain = [('id', 'in', pricelist_categ_ids)]
    #         elif self.config_id.limit_categories and self.config_id.iface_available_categ_ids:
    #             domain = [('id', 'in', self.config_id.iface_available_categ_ids.ids)]
    #     else:
    #         # Fallback: POS category limits from config
    #         if self.config_id.limit_categories and self.config_id.iface_available_categ_ids:
    #             domain = [('id', 'in', self.config_id.iface_available_categ_ids.ids)]
    #
    #     return {
    #         'search_params': {
    #             'domain': domain,
    #             'fields': ['id', 'name', 'parent_id', 'child_id', 'write_date', 'has_image'],
    #         }
    #     }

    def _loader_params_product_product(self):
        pricelist = self.config_id.pricelist_id
        pricelist_product_ids = []
        if pricelist:
            pricelist_product_ids = self.env['product.pricelist.item'].search([
                ('pricelist_id', '=', pricelist.id),
            ]).mapped('product_tmpl_id.product_variant_id').ids
        # domain = []
        if pricelist_product_ids:
            domain = [('id', 'in', pricelist_product_ids)]
            # domain.append([domain, [('id', 'in', pricelist_product_ids)]])
        else:
            domain = [
                '&', '&',
                ('sale_ok', '=', True),
                ('available_in_pos', '=', True),
                '|',
                ('company_id', '=', self.config_id.company_id.id),
                ('company_id', '=', False),
            ]
        if self.config_id.iface_tipproduct:
            domain = OR([domain, [('id', '=', self.config_id.tip_product_id.id)]])

        return {
            'search_params': {
                'domain': domain,
                'fields': [
                    'id', 'display_name', 'lst_price', 'standard_price', 'categ_id', 'pos_categ_id', 'taxes_id',
                    'barcode',
                    'default_code', 'to_weight', 'uom_id', 'description_sale', 'description', 'product_tmpl_id',
                    'tracking',
                    'available_in_pos', 'attribute_line_ids', 'active', '__last_update', 'image_128'
                ],
                'order': 'sequence,default_code,name',
            },
            'context': {'display_default_code': False},
        }


    def _loader_params_pos_session(self):
        result = super()._loader_params_pos_session()
        result['search_params']['fields'].append('cashier_id')
        return result

    def update_closing_control_state_session(self, notes):
        # Prevent closing the session again if it was already closed
        if self.state == 'closed':
            raise UserError(_('This session is already closed.'))
        # Prevent the session to be opened again.
        employee_ids = self.order_ids.mapped('employee_id.id')

        # Check if any employee IDs are found
        if employee_ids:
            # Take the last employee ID from the list
            last_employee_id = employee_ids[0]
        else:
            user = self.env.user
            # If no employee IDs found, handle the case here
            # For example, raise an error or set a default employee_id
            last_employee_id = last_employee_id = user.employee_id.id if user.employee_id else False
        self.write({'state': 'closing_control', 'cashier_id':last_employee_id,'stop_at': fields.Datetime.now()},)
        # self.write({'state': 'closing_control','stop_at': fields.Datetime.now()},)
        self._post_cash_details_message('Closing', self.cash_register_difference, notes)

    def _validate_session(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        res = super()._validate_session(balancing_account, amount_to_balance, bank_payment_method_diffs)
        if self.move_id.line_ids:
            for move_line in self.move_id.line_ids:
                move_line.cashier_id = self.cashier_id
        return res

    def _get_partners_domain(self):
        return []

    def _loader_params_res_partner(self):
        for rec in self:
            return {
                'search_params': {
                    'domain': rec._get_partners_domain(),
                    'fields': [
                        'name', 'street', 'city', 'state_id', 'country_id', 'vat', 'lang', 'phone', 'zip', 'mobile', 'email',
                        'barcode', 'write_date', 'property_account_position_id', 'property_product_pricelist', 'parent_name',
                        'membership_no', 'status'
                    ],
                },
            }

        return super(KGPosSession, self)._loader_params_res_partner()

    def _loader_params_res_company(self):
        return {
            'search_params': {
                'domain': [('id', '=', self.company_id.id)],
                'fields': [
                    'currency_id', 'email', 'website', 'company_registry', 'vat', 'name', 'phone', 'partner_id', 'zip',
                    'street', 'street2', 'city', 'country_id', 'state_id', 'tax_calculation_rounding_method',
                    'nomenclature_id', 'point_of_sale_use_ticket_qr_code',
                ],
            }
        }
        return super(KGPosSession, self)._loader_params_res_company()

    def _get_pos_ui_res_partner(self, params):
        if not self.config_id.limited_partners_loading:
            return self.env['res.partner'].search_read(**params['search_params'])
        partner_ids = [res[0] for res in self.config_id.get_limited_partners_loading()]
        # Need to search_read because get_limited_partners_loading
        # might return a partner id that is not accessible.
        params['search_params']['domain'] = [('id', 'in', partner_ids), ('status', '=', 'active')]
        return self.env['res.partner'].search_read(**params['search_params'])

        return super(KGPosSession, self)._get_pos_ui_res_partner()

    def _prepare_line(self, order_line):
        """ Derive from order_line the order date, income account, amount and taxes information.

        These information will be used in accumulating the amounts for sales and tax lines.
        """
        def get_income_account(order_line):
            product = order_line.product_id
            if self.config_id.get_product_income_account(product):
                return self.config_id.get_product_income_account(product)
            else:
                income_account = product.with_company(order_line.company_id)._get_product_accounts()['income'] or self.config_id.journal_id.default_account_id
                if not income_account:
                    raise UserError(_('Please define income account for this product: "%s" (id:%d).')
                                    % (product.name, product.id))
                return order_line.order_id.fiscal_position_id.map_account(income_account)

        tax_ids = order_line.tax_ids_after_fiscal_position\
                    .filtered(lambda t: t.company_id.id == order_line.order_id.company_id.id)
        sign = -1 if order_line.qty >= 0 else 1
        price = sign * order_line.price_unit * (1 - (order_line.discount or 0.0) / 100.0)
        # The 'is_refund' parameter is used to compute the tax tags. Ultimately, the tags are part
        # of the key used for summing taxes. Since the POS UI doesn't support the tags, inconsistencies
        # may arise in 'Round Globally'.
        check_refund = lambda x: x.qty * x.price_unit < 0
        is_refund = check_refund(order_line)
        tax_data = tax_ids.compute_all(price_unit=price, quantity=abs(order_line.qty), currency=self.currency_id, is_refund=is_refund, fixed_multiplicator=sign)
        taxes = tax_data['taxes']
        # For Cash based taxes, use the account from the repartition line immediately as it has been paid already
        for tax in taxes:
            tax_rep = self.env['account.tax.repartition.line'].browse(tax['tax_repartition_line_id'])
            tax['account_id'] = tax_rep.account_id.id
        date_order = order_line.order_id.date_order
        taxes = [{'date_order': date_order, **tax} for tax in taxes]
        return {
            'date_order': order_line.order_id.date_order,
            'income_account_id': get_income_account(order_line).id,
            'amount': order_line.price_subtotal,
            'taxes': taxes,
            'base_tags': tuple(tax_data['base_tags']),
        }
    def _is_capture_system_activated(self):
        # Enabled by default, but can be disabled manually if needed (error, crashs, storage issue due to number of attachments)
        return str2bool(self.env['ir.config_parameter'].sudo().get_param('point_of_sale.capture_unprocessed_order', True))

    def _handle_order_process_fail(self, order: dict, exception: Exception, draft: bool):
        if not self._is_capture_system_activated():
            return

        if draft:
            # draft will be set when we receive a restaurant order that was not validated yet
            # if we capture it, it will create tons of (a priori) irrelevant attachments
            # So we capture only restaurant order that are validated
            _logger.info("order '%s' was not captured as it is draft", order['data']['name'])
            return

        self.env.cr.rollback()  # It would have rollback anyway as it was raising an exception
        self.sudo()._process_order_process_fail(order, exception, self.env.user.id)
        self.env.cr.commit()  # Make sure that our created records are stored

    def _accumulate_amounts(self, data):
        # Accumulate the amounts for each accounting lines group
        # Each dict maps `key` -> `amounts`, where `key` is the group key.
        # E.g. `combine_receivables_bank` is derived from pos.payment records
        # in the self.order_ids with group key of the `payment_method_id`
        # field of the pos.payment record.
        amounts = lambda: {'amount': 0.0, 'amount_converted': 0.0}
        tax_amounts = lambda: {'amount': 0.0, 'amount_converted': 0.0, 'base_amount': 0.0,
                               'base_amount_converted': 0.0}
        split_receivables_bank = defaultdict(amounts)
        split_receivables_cash = defaultdict(amounts)
        split_receivables_pay_later = defaultdict(amounts)
        combine_receivables_bank = defaultdict(amounts)
        combine_receivables_cash = defaultdict(amounts)
        combine_receivables_pay_later = defaultdict(amounts)
        combine_invoice_receivables = defaultdict(amounts)
        split_invoice_receivables = defaultdict(amounts)
        sales = defaultdict(amounts)
        taxes = defaultdict(tax_amounts)
        stock_expense = defaultdict(amounts)
        stock_return = defaultdict(amounts)
        stock_output = defaultdict(amounts)
        rounding_difference = {'amount': 0.0, 'amount_converted': 0.0}
        # Track the receivable lines of the order's invoice payment moves for reconciliation
        # These receivable lines are reconciled to the corresponding invoice receivable lines
        # of this session's move_id.
        combine_inv_payment_receivable_lines = defaultdict(lambda: self.env['account.move.line'])
        split_inv_payment_receivable_lines = defaultdict(lambda: self.env['account.move.line'])
        rounded_globally = self.company_id.tax_calculation_rounding_method == 'round_globally'
        pos_receivable_account = self.company_id.account_default_pos_receivable_account_id
        currency_rounding = self.currency_id.rounding
        for order in self.order_ids:
            if order.state != 'cancel':
                order_is_invoiced = order.is_invoiced
                for payment in order.payment_ids:
                    amount = payment.amount
                    if float_is_zero(amount, precision_rounding=currency_rounding):
                        continue
                    date = payment.payment_date
                    payment_method = payment.payment_method_id
                    is_split_payment = payment.payment_method_id.split_transactions
                    payment_type = payment_method.type

                    # If not pay_later, we create the receivable vals for both invoiced and uninvoiced orders.
                    #   Separate the split and aggregated payments.
                    # Moreover, if the order is invoiced, we create the pos receivable vals that will balance the
                    # pos receivable lines from the invoice payments.
                    if payment_type != 'pay_later':
                        if is_split_payment and payment_type == 'cash':
                            split_receivables_cash[payment] = self._update_amounts(split_receivables_cash[payment],
                                                                                   {'amount': amount}, date)
                        elif not is_split_payment and payment_type == 'cash':
                            combine_receivables_cash[payment_method] = self._update_amounts(
                                combine_receivables_cash[payment_method], {'amount': amount}, date)
                        elif is_split_payment and payment_type == 'bank':
                            split_receivables_bank[payment] = self._update_amounts(split_receivables_bank[payment],
                                                                                   {'amount': amount}, date)
                        elif not is_split_payment and payment_type == 'bank':
                            combine_receivables_bank[payment_method] = self._update_amounts(
                                combine_receivables_bank[payment_method], {'amount': amount}, date)

                        # Create the vals to create the pos receivables that will balance the pos receivables from invoice payment moves.
                        if order_is_invoiced:
                            if is_split_payment:
                                split_inv_payment_receivable_lines[
                                    payment] |= payment.account_move_id.line_ids.filtered(
                                    lambda line: line.account_id == pos_receivable_account)
                                split_invoice_receivables[payment] = self._update_amounts(
                                    split_invoice_receivables[payment], {'amount': payment.amount},
                                    order.date_order)
                            else:
                                combine_inv_payment_receivable_lines[
                                    payment_method] |= payment.account_move_id.line_ids.filtered(
                                    lambda line: line.account_id == pos_receivable_account)
                                combine_invoice_receivables[payment_method] = self._update_amounts(
                                    combine_invoice_receivables[payment_method], {'amount': payment.amount},
                                    order.date_order)

                    # If pay_later, we create the receivable lines.
                    #   if split, with partner
                    #   Otherwise, it's aggregated (combined)
                    # But only do if order is *not* invoiced because no account move is created for pay later invoice payments.
                    if payment_type == 'pay_later' and not order_is_invoiced:
                        if is_split_payment:
                            split_receivables_pay_later[payment] = self._update_amounts(
                                split_receivables_pay_later[payment], {'amount': amount}, date)
                        elif not is_split_payment:
                            combine_receivables_pay_later[payment_method] = self._update_amounts(
                                combine_receivables_pay_later[payment_method], {'amount': amount}, date)

                if not order_is_invoiced:
                    order_taxes = defaultdict(tax_amounts)
                    for order_line in order.lines:
                        line = self._prepare_line(order_line)
                        # Combine sales/refund lines
                        sale_key = (
                            # account
                            line['income_account_id'],
                            # sign
                            -1 if line['amount'] < 0 else 1,
                            # for taxes
                            tuple((tax['id'], tax['account_id'], tax['tax_repartition_line_id']) for tax in
                                  line['taxes']),
                            line['base_tags'],
                        )
                        sales[sale_key] = self._update_amounts(sales[sale_key], {'amount': line['amount']},
                                                               line['date_order'], round=False)
                        sales[sale_key].setdefault('tax_amount', 0.0)
                        # Combine tax lines
                        for tax in line['taxes']:
                            tax_key = (
                            tax['account_id'] or line['income_account_id'], tax['tax_repartition_line_id'],
                            tax['id'], tuple(tax['tag_ids']))
                            sales[sale_key]['tax_amount'] += tax['amount']
                            order_taxes[tax_key] = self._update_amounts(
                                order_taxes[tax_key],
                                {'amount': tax['amount'], 'base_amount': tax['base']},
                                tax['date_order'],
                                round=not rounded_globally
                            )
                    for tax_key, amounts in order_taxes.items():
                        if rounded_globally:
                            amounts = self._round_amounts(amounts)
                        for amount_key, amount in amounts.items():
                            taxes[tax_key][amount_key] += amount

                    if self.company_id.anglo_saxon_accounting and order.picking_ids.ids:
                        # Combine stock lines
                        stock_moves = self.env['stock.move'].sudo().search([
                            ('picking_id', 'in', order.picking_ids.ids),
                            ('company_id.anglo_saxon_accounting', '=', True),
                            ('product_id.categ_id.property_valuation', '=', 'real_time')
                        ])
                        for move in stock_moves:
                            exp_key = move.product_id._get_product_accounts()['expense']
                            out_key = move.product_id.categ_id.property_stock_account_output_categ_id
                            signed_product_qty = move.product_qty
                            if move._is_in():
                                signed_product_qty *= -1
                            amount = signed_product_qty * move.product_id._compute_average_price(0,
                                                                                                 move.quantity_done,
                                                                                                 move)
                            stock_expense[exp_key] = self._update_amounts(stock_expense[exp_key],
                                                                          {'amount': amount}, move.picking_id.date,
                                                                          force_company_currency=True)
                            if move._is_in():
                                stock_return[out_key] = self._update_amounts(stock_return[out_key],
                                                                             {'amount': amount},
                                                                             move.picking_id.date,
                                                                             force_company_currency=True)
                            else:
                                stock_output[out_key] = self._update_amounts(stock_output[out_key],
                                                                             {'amount': amount},
                                                                             move.picking_id.date,
                                                                             force_company_currency=True)

                    if self.config_id.cash_rounding:
                        diff = order.amount_paid - order.amount_total
                        rounding_difference = self._update_amounts(rounding_difference, {'amount': diff},
                                                                   order.date_order)

                    # Increasing current partner's customer_rank
                    partners = (order.partner_id | order.partner_id.commercial_partner_id)
                    partners._increase_rank('customer_rank')

        if self.company_id.anglo_saxon_accounting:
            global_session_pickings = self.picking_ids.filtered(lambda p: not p.pos_order_id)
            if global_session_pickings:
                stock_moves = self.env['stock.move'].sudo().search([
                    ('picking_id', 'in', global_session_pickings.ids),
                    ('company_id.anglo_saxon_accounting', '=', True),
                    ('product_id.categ_id.property_valuation', '=', 'real_time'),
                ])
                for move in stock_moves:
                    exp_key = move.product_id._get_product_accounts()['expense']
                    out_key = move.product_id.categ_id.property_stock_account_output_categ_id
                    signed_product_qty = move.product_qty
                    if move._is_in():
                        signed_product_qty *= -1
                    amount = signed_product_qty * move.product_id._compute_average_price(0, move.quantity_done,
                                                                                         move)
                    stock_expense[exp_key] = self._update_amounts(stock_expense[exp_key], {'amount': amount},
                                                                  move.picking_id.date, force_company_currency=True)
                    if move._is_in():
                        stock_return[out_key] = self._update_amounts(stock_return[out_key], {'amount': amount},
                                                                     move.picking_id.date,
                                                                     force_company_currency=True)
                    else:
                        stock_output[out_key] = self._update_amounts(stock_output[out_key], {'amount': amount},
                                                                     move.picking_id.date,
                                                                     force_company_currency=True)
        MoveLine = self.env['account.move.line'].with_context(check_move_validity=False, skip_invoice_sync=True)

        data.update({
            'taxes': taxes,
            'sales': sales,
            'stock_expense': stock_expense,
            'split_receivables_bank': split_receivables_bank,
            'combine_receivables_bank': combine_receivables_bank,
            'split_receivables_cash': split_receivables_cash,
            'combine_receivables_cash': combine_receivables_cash,
            'combine_invoice_receivables': combine_invoice_receivables,
            'split_receivables_pay_later': split_receivables_pay_later,
            'combine_receivables_pay_later': combine_receivables_pay_later,
            'stock_return': stock_return,
            'stock_output': stock_output,
            'combine_inv_payment_receivable_lines': combine_inv_payment_receivable_lines,
            'rounding_difference': rounding_difference,
            'MoveLine': MoveLine,
            'split_invoice_receivables': split_invoice_receivables,
            'split_inv_payment_receivable_lines': split_inv_payment_receivable_lines,
        })
        return data


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    cashier_id = fields.Many2one('hr.employee', string='Cashier')
