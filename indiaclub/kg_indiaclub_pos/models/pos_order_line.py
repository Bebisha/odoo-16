import logging

import pytz
import re

from odoo import api, fields, models, tools, _
from random import randrange

import base64

from odoo.tools import float_is_zero

_logger = logging.getLogger(__name__)

class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    discount_amount = fields.Float(string='Discount', compute='compute_discount_amount')
    total_amount = fields.Float(compute='compute_total_amount')

    @api.depends('price_unit', 'discount', 'qty')
    def compute_discount_amount(self):
        for record in self:
            record.discount_amount = ((record.discount / 100) * (record.price_unit * record.qty))

    @api.depends('price_unit', 'qty')
    def compute_total_amount(self):
        for record in self:
            record.total_amount = record.price_unit * record.qty


class KGPosOrder(models.Model):
    _inherit = 'pos.order'

    order_name = fields.Char(string='Order Name')

    @api.model
    def _add_mail_attachment(self, name, ticket):
        filename = 'Receipt-' + name + '.jpg'
        receipt = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': ticket,
            'res_model': 'pos.order',
            'res_id': self.ids[0],
            'mimetype': 'image/jpeg',
        })
        attachment = [(4, receipt.id)]
        if self.mapped('account_move'):
            if self.partner_id.membership_no:
                report = self.env['ir.actions.report']._render_qweb_pdf("tax_invoice.action_report_member_invoice",
                                                                        self.account_move.ids[0])
            else:
                report = self.env['ir.actions.report']._render_qweb_pdf("account.account_invoices",
                                                                        self.account_move.ids[0])
            filename = name + '.pdf'
            invoice = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(report[0]),
                'res_model': 'pos.order',
                'res_id': self.ids[0],
                'mimetype': 'application/x-pdf'
            })
            attachment += [(4, invoice.id)]
        return super()._add_mail_attachment(name, ticket)

    def _is_the_same_order(self, data, existing_order):
        received_payments = [(p[2]['amount'], p[2]['payment_method_id']) for p in data['statement_ids']]
        existing_payments = [(p.amount, p.payment_method_id.id) for p in existing_order.payment_ids]

        for amount, payment_method in received_payments:
            if not any(
                float_is_zero(amount - ex_amount, precision_rounding=existing_order.currency_id.rounding) and payment_method == ex_payment_method
                for ex_amount, ex_payment_method in existing_payments
            ):
                return False

        if len(data['lines']) != len(existing_order.lines):
            return False

        received_lines = sorted([(l[2]['product_id'], l[2]['qty'], l[2]['price_unit']) for l in data['lines']])
        existing_lines = sorted([(l.product_id.id, l.qty, l.price_unit) for l in existing_order.lines])

        if received_lines != existing_lines:
            return False

        return True

    @api.model
    def create_from_ui(self, orders, draft=False):
        """ Create and update Orders from the frontend PoS application.

        Create new orders and update orders that are in draft status. If an order already exists with a status
        diferent from 'draft'it will be discareded, otherwise it will be saved to the database. If saved with
        'draft' status the order can be overwritten later by this function.

        :param orders: dictionary with the orders to be created.
        :type orders: dict.
        :param draft: Indicate if the orders are ment to be finalised or temporarily saved.
        :type draft: bool.
        :Returns: list -- list of db-ids for the created and updated orders.
        """
        order_names = [order['data']['name'] for order in orders]
        sync_token = randrange(100000000)  # Use to differentiate 2 parallels calls to this function in the logs
        _logger.info("Start PoS synchronisation #%d for PoS orders references: %s (draft: %s)", sync_token, order_names,
                     draft)
        order_ids = []
        for order in orders:
            order_name = order['data']['name']
            existing_draft_order = None

            if 'server_id' in order['data'] and order['data']['server_id']:
                # if the server id exists, it must only search based on the id
                existing_draft_order = self.env['pos.order'].search(
                    ['&', ('id', '=', order['data']['server_id']), ('state', '=', 'draft')], limit=1)

                # if there is no draft order, skip processing this order
                if not existing_draft_order:
                    continue
            if not existing_draft_order:
                existing_draft_order = self.env['pos.order'].search(
                    ['&', ('pos_reference', '=', order['data']['receipt_no']), ('state', '=', 'draft')], limit=1)
            try:
                if existing_draft_order:
                    order_ids.append(self._process_order(order, draft, existing_draft_order))
                else:
                    existing_orders = self.env['pos.order'].search(
                        [('pos_reference', '=', order['data']['receipt_no'])])
                    if all(not self._is_the_same_order(order['data'], existing_order) for existing_order in
                           existing_orders):
                        order_ids.append(self._process_order(order, draft, False))
            except Exception as e:
                _logger.exception("An error occurred when processing the PoS order %s", order_name)
                pos_session = self.env['pos.session'].browse(order['data']['pos_session_id'])
                pos_session._handle_order_process_fail(order, e, draft)
                raise
        res = self.env['pos.order'].search_read(domain=[('id', 'in', order_ids)],
                                                fields=['id', 'pos_reference', 'account_move'], load=False)
        _logger.info("Finish PoS synchronisation #%d with result: %s", sync_token, res)
        return res

    def _order_fields(self, ui_order):
        order_fields = super(KGPosOrder, self)._order_fields(ui_order)
        order_fields['pos_reference'] = ui_order.get('receipt_no')
        order_fields['order_name'] = ui_order.get('name')
        return order_fields

    def _export_for_ui(self, order):
        timezone = pytz.timezone(self._context.get('tz') or self.env.user.tz or 'UTC')
        r = re.search(r"\d{1,}/\d{5,}", order.pos_reference)
        if r:
            return {
                'lines': [[0, 0, line] for line in order.lines.export_for_ui()],
                'statement_ids': [[0, 0, payment] for payment in order.payment_ids.export_for_ui()],
                'name': order.pos_reference,
                'receipt_no': order.pos_reference,
                # 'uid': re.search('([0-9-]){14}', order.pos_reference).group(0),
                'uid': re.search(r"\d{1,}/\d{5,}", order.pos_reference).group(0),
                'amount_paid': order.amount_paid,
                'amount_total': order.amount_total,
                'amount_tax': order.amount_tax,
                'amount_return': order.amount_return,
                'pos_session_id': order.session_id.id,
                'pricelist_id': order.pricelist_id.id,
                'partner_id': order.partner_id.id,
                'user_id': order.user_id.id,
                'sequence_number': order.sequence_number,
                'creation_date': str(order.date_order.astimezone(timezone)),
                'fiscal_position_id': order.fiscal_position_id.id,
                'to_invoice': order.to_invoice,
                'to_ship': order.to_ship,
                'state': order.state,
                'account_move': order.account_move.id,
                'id': order.id,
                'is_tipped': order.is_tipped,
                'tip_amount': order.tip_amount,
                'access_token': order.access_token,
                'table_id': order.table_id.id,
                'employee_id': order.employee_id.id,
            }

    def _get_domain_for_draft_orders(self, table_ids):
        """ Get the domain to search for draft orders on a table.
        :param table_ids: Ids of the selected tables.
        :type table_ids: list of int.
        "returns: list -- list of tuples that represents a domain.
        """
        return [('state', '=', 'draft'), ('table_id', 'in', table_ids)]

    def _add_activated_coupon_to_draft_orders(self, table_orders):
        """This function is here to be overriden"""
        return table_orders

    def get_table_draft_orders(self, table_ids):
        table_orders = self.search_read(
            domain=self._get_domain_for_draft_orders(table_ids),
            fields=self._get_fields_for_draft_order())

        self._get_order_lines(table_orders)
        self._get_payment_lines(table_orders)

        for order in table_orders:
            r = re.search(r"\d{1,}/\d{5,}", order['pos_reference'])
            if r:
                order['pos_session_id'] = order['session_id'][0]
                order['uid'] = re.search(r"\d{1,}/\d{5,}", order['pos_reference']).group(0)
                order['receipt_no'] = order['pos_reference']
                order['name'] = order['pos_reference']
                order['creation_date'] = order['create_date']
                order['server_id'] = order['id']
                if order['fiscal_position_id']:
                    order['fiscal_position_id'] = order['fiscal_position_id'][0]
                if order['pricelist_id']:
                    order['pricelist_id'] = order['pricelist_id'][0]
                if order['partner_id']:
                    order['partner_id'] = order['partner_id'][0]
                if order['table_id']:
                    order['table_id'] = order['table_id'][0]

                if not 'lines' in order:
                    order['lines'] = []
                if not 'statement_ids' in order:
                    order['statement_ids'] = []

                del order['id']
                del order['session_id']
                del order['pos_reference']
                del order['create_date']
        return self._add_activated_coupon_to_draft_orders(table_orders)
