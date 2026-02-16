# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#    See LICENSE file for full copyright and licensing details.
#################################################################################

import logging
import pprint
import werkzeug

from odoo import http, fields
from odoo.http import request
from odoo.addons.payment.controllers.portal import PaymentPortal

_logger = logging.getLogger(__name__)


class CCAvenueCheckoutController(http.Controller):

    _checkout_return_url = '/payment/ccavenue/return'
    _checkout_cancel_url = '/payment/ccavenue/cancel'

    @http.route(_checkout_return_url, type='http', auth='public', csrf=False, save_session=False)
    def ccavenue_return_from_checkout(self, **post):
        """CCAvenue."""
        reference = post.get('reference')
        _logger.info('CCAvenue: returned with post data %s', pprint.pformat(post))

        if not reference or not post.get('encResp'):
            _logger.warning("Missing reference or encResp in callback.")
            return werkzeug.utils.redirect('/payment/status?error=1')

        tx = request.env['payment.transaction'].sudo().search([('reference', '=', reference)], limit=1)
        if not tx:
            _logger.error(f"No transaction found for reference {reference}")
            return werkzeug.utils.redirect('/payment/status?error=1')

        data = tx.provider_id._get_decrypted_response(post.get('encResp'))
        _logger.info('CCAvenue: Decrypted response %s', pprint.pformat(data))

        order_status = data.get('order_status')
        sale_orders = tx.sale_order_ids.sudo()
        last_invoice = None

        if tx.is_mobile:
            if order_status == 'Success' and sale_orders:
                tx.sudo()._set_done()
                request.env.cr.commit()
                _logger.info(f"Transaction {tx.id} marked as done.")

                journal = request.env['account.journal'].sudo().search([
                    ('type', '=', 'bank'),
                    ('inbound_payment_method_line_ids.payment_method_id.name', '=', 'CCAvenue')
                ], limit=1)

                user = request.env['res.users'].sudo().search([
                    ('partner_id', '=', tx.partner_id.id),
                    ('active', '=', True)
                ], limit=1)

                user_id = user.id if user else request.env.ref('base.public_user').id

                env_user = request.env(user=user_id)

                for sale in sale_orders.with_env(env_user).sudo():
                    if sale.state != 'sale':
                        sale.sudo().action_confirm()
                        request.env.cr.commit()

                    invoice = sale.sudo().invoice_ids.filtered(lambda inv: inv.state == 'posted')
                    invoice = invoice[0] if invoice else None
                    payment = getattr(sale.sudo(), 'payment_id', False)
                    request.env.cr.commit()

                    if not payment and invoice:
                        payment = env_user['account.payment'].sudo().search([
                            ('state', '=', 'posted'),
                            ('partner_id', '=', invoice.partner_id.id),
                            ('reconciled_invoice_ids', 'in', invoice.id)
                        ], limit=1)
                        if payment:
                            sale.sudo().payment_id = payment.id
                            request.env.cr.commit()

                    if not payment:
                        payment_vals = {
                            'payment_type': 'inbound',
                            'partner_type': 'customer',
                            'partner_id': sale.partner_id.id,
                            'amount': sale.amount_total,
                            'journal_id': journal.id if journal else False,
                            'date': fields.Date.today(),
                            'ref': sale.name,
                            'user_id': user_id,
                        }
                        payment = env_user['account.payment'].sudo().create(payment_vals)
                        request.env.cr.commit()
                        sale.sudo().payment_id = payment.id
                        payment.sudo().action_post()
                        request.env.cr.commit()

                    if not invoice:
                        invoice = sale.sudo().with_context(raise_if_nothing_to_invoice=False)._create_invoices()
                        request.env.cr.commit()
                        invoice.sudo().action_post()
                        request.env.cr.commit()

                    if payment and invoice:
                        receivable_accounts = invoice.sudo().line_ids.mapped('account_id').filtered(
                            lambda acc: acc.account_type == 'asset_receivable'
                        )
                        lines_to_reconcile = (payment.sudo().line_ids + invoice.sudo().line_ids).filtered(
                            lambda line: line.account_id in receivable_accounts and not line.reconciled
                        )
                        if lines_to_reconcile:
                            lines_to_reconcile.sudo().reconcile()
                            request.env.cr.commit()

                    last_invoice = payment or last_invoice

                if last_invoice:
                    return werkzeug.utils.redirect(f'/payment/success_page/{last_invoice.id}')
                return werkzeug.utils.redirect('/payment/success_page/0')

            elif order_status == 'Failure' or order_status == 'Aborted':
                tx.sudo()._set_canceled()
                return werkzeug.utils.redirect('/payment/failed')

            elif order_status == 'Invalid':
                tx.sudo()._set_error(data.get('status_message', 'Invalid Transaction'))
                return werkzeug.utils.redirect('/payment/invalid')

            else:
                tx.sudo()._set_pending()
                return werkzeug.utils.redirect('/payment/pending')

        else:
            tx.sudo()._handle_notification_data('ccavenue_checkout', data)
            return werkzeug.utils.redirect('/payment/status')

    @http.route(_checkout_cancel_url, type='http', auth='public', csrf=False, save_session=False)
    def ccavenue_cancel_from_checkout(self, **post):
        reference = post.get('reference')
        _logger.info(
                'ccavenue: cancelled from the ccavenue with post data %s', pprint.pformat(post))
        if reference and post.get('encResp'):
            tx = request.env['payment.transaction'].sudo().search(
                [('reference', '=', reference)], limit=1)
            data = tx.provider_id._get_decrypted_response(post.get('encResp'))
            _logger.info(
                'ccavenue: entering form_feedback cancelled with post data %s', pprint.pformat(data))
            tx.sudo(
            )._handle_notification_data('ccavenue_checkout',data)
        return werkzeug.utils.redirect('/payment/status')

    @http.route('/payment/success_page/<int:invoice_id>', type='http', auth='public', website=True)
    def payment_success_page(self, invoice_id):
        invoice = None
        if invoice_id:
            invoice = request.env['account.payment'].sudo().browse(invoice_id)
        return request.render('payment_ccavenue_checkout.template_payment_success', {'invoice': invoice})


    @http.route('/payment/failed', type='http', auth='public', website=True)
    def payment_failed(self, **kwargs):
        return request.render('payment_ccavenue_checkout.payment_failed_template')

    @http.route('/payment/invalid', type='http', auth='public', website=True)
    def payment_invalid(self, **kwargs):
        return request.render('payment_ccavenue_checkout.payment_invalid_template')

    @http.route('/payment/pending', type='http', auth='public', website=True)
    def payment_pending(self, **kwargs):
        return request.render('payment_ccavenue_checkout.payment_pending_template')

#
class InheritPaymentPortal(PaymentPortal):
    @http.route(
        '/payment/pay', type='http', auth='public', website=True, methods=['GET'], sitemap=False
    )
    def payment_pay(
        self, reference=None, amount=None, currency_id=None, partner_id=None,
        company_id=None, provider_id=None, access_token=None, **kwargs
    ):
        if not request.env.user or request.env.user._is_public():
            full_path = request.httprequest.full_path
            encoded_path = werkzeug.urls.url_quote(full_path)
            return request.redirect(f'/web/login?redirect={encoded_path}')

        sale_order = request.env['sale.order'].sudo().search([('name', '=', reference)], limit=1)
        if sale_order:
            if not sale_order.is_portal:
                sale_order.is_portal = True

        return super().payment_pay(
            reference=reference,
            amount=amount,
            currency_id=currency_id,
            partner_id=partner_id,
            company_id=company_id,
            provider_id=provider_id,
            access_token=access_token,
            **kwargs
        )
