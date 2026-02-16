# -*- coding: utf-8 -*-
from odoo.tools.float_utils import float_compare
from odoo.addons.payment.models.payment_provider import ValidationError
from odoo import api, fields, models, _, SUPERUSER_ID
import logging, requests, json, hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

_logger = logging.getLogger(__name__)


class PaymentTransactionCCavenue(models.Model):
    _inherit = 'payment.transaction'

    is_ccavenue_checkout = fields.Boolean(string="Is CCAvenue")
    ccavenue_payment_link = fields.Char(string="CcAvenue Payment Link")
    ccavenue_tx_id = fields.Char(string="CCAvenue Bank Ref No", readonly=True)
    ccavenue_status = fields.Char(string="CCAvenue Status", readonly=True)
    is_mobile = fields.Boolean()

    def prepare_tx_values(self, processing_values):
        record_currency = self.env['res.currency'].browse(processing_values.get('currency_id'))
        processing_values.update({'billing_partner_name': self.partner_name,
                                  'billing_partner_address': self.partner_address,
                                  'billing_partner_city': self.partner_city,
                                  'billing_partner_state': self.partner_state_id.code,
                                  'billing_partner_zip': self.partner_zip,
                                  'billing_partner_country': self.partner_country_id.code,
                                  'billing_partner_phone': self.partner_phone,
                                  'billing_partner_email': self.partner_email,
                                  'order_id': processing_values.get('reference'),
                                  'currency': record_currency.name,
                                  })
        return processing_values

    # ********default core method*************
    def _get_specific_rendering_values(self, processing_values):
        super()._get_specific_rendering_values(processing_values)
        if self.provider_code != 'ccavenue_checkout':
            return

        tx_values = self.prepare_tx_values(processing_values)
        processing_values = self.provider_id.ccavenue_checkout_form_generate_values(tx_values)
        return processing_values

    @api.model
    def _get_tx_from_notification_data(self, provider_code, data):
        tx = super()._get_tx_from_notification_data(provider_code, data)
        if provider_code != 'ccavenue_checkout':
            return tx
        bank_ref = data.get('bank_ref_no', False)
        reference = data.get('order_id', False)
        tracking_id = data.get('tracking_id', False)
        if not bank_ref or not reference or not tracking_id:
            raise ValidationError(
                _('ccavenue: received data with missing bank ref (%s) or reference (%s) or tracking id (%s)') % (
                    bank_ref, reference, tracking_id))

        txs = self.env['payment.transaction'].search(
            [('reference', '=', reference)])
        if not txs or len(txs) > 1:
            error_msg = 'ccavenue: received data for reference %s' % (
                reference)
            if not txs:
                error_msg += '; no order found'
            else:
                error_msg += '; multiple order found'
            _logger.info(error_msg)
            raise ValidationError(error_msg)
        return txs[0]

    def _ccavenue_checkout_form_get_invalid_parameters(self, data):
        invalid_parameters = []

        if self.reference and data['order_id'] != self.reference:
            invalid_parameters.append(
                ('Order Id', data['order_id'], self.reference))
        if float_compare(float(data['amount']), self.amount, 2) != 0:
            invalid_parameters.append(
                ('Amount', data['amount'], '%.2f' % self.amount))
        if data['currency'] != self.currency_id.name:
            invalid_parameters.append(
                ('Currency', data['currency'], self.currency_id.name))
        return invalid_parameters

    def _process_notification_data(self, data):
        super()._process_notification_data(data)
        if self.provider_code != 'ccavenue_checkout':
            return
        status = data['order_status']
        result = self.write({
            'write_date': fields.Datetime.now(),
            'is_ccavenue_checkout': True,
            'provider_reference': data['tracking_id'],
            'ccavenue_tx_id': data['bank_ref_no'],
            'state_message': data['status_message']
        })

        if status == 'Success':
            self.sudo()._set_done()
        elif status == 'Failure' or status == 'Aborted':
            self._set_canceled()
        elif status == 'Invalid':
            self._set_error(data['status_message'])
        else:
            self._set_pending()
        self.sudo()._log_payment_transaction_data(data)
        return result

    def _log_message_on_linked_documents(self, message):
        """Log a message on payments, invoices, and sales orders linked to the transaction.

        Always use the logged-in user (never OdooBot).
        """
        self.ensure_one()
        author_id = self.env.user.partner_id.id  # ✅ always logged user

        if self.source_transaction_id:
            for invoice in self.source_transaction_id.invoice_ids:
                invoice.message_post(body=message, author_id=author_id)

            payment_id = self.source_transaction_id.payment_id
            if payment_id:
                payment_id.message_post(body=message, author_id=author_id)

        for invoice in self.invoice_ids:
            invoice.message_post(body=message, author_id=author_id)

        for order in self.sale_order_ids:
            order.message_post(body=message, author_id=author_id)

    def _get_payment_transaction_status_message(self, data):
        self.ensure_one()
        message = _('''A transaction %s with %s Completed. Related payment response recieved as <br/> 
                    Order ID = %s <br/>
                    Tracking Id = %s <br/>
                    Bank Ref No = %s <br/>
                    Order Status = %s <br/>
                    Failure Message = %s <br/>
                    Payment Mode = %s <br/>
                    Status Code = %s <br/>
                    Status Message = %s <br/>
                    Currency = %s <br/>
                    Amount = %s <br/>
                    ''')
        message_vals = (self.reference, self.provider_id.name, data['order_id'],
                        data['tracking_id'], data['bank_ref_no'], data['order_status'], data['failure_message'],
                        data['payment_mode'], data['status_code'], data['status_message'], data['currency'],
                        data['amount'])

        return message % message_vals

    def _log_payment_transaction_data(self, data):
        '''Log the message saying the transaction has been
        processed by the acquirer.
        '''
        for trans in self:
            post_message = trans._get_payment_transaction_status_message(data)
            tx_order = []
            if hasattr(trans, 'sale_order_ids') and trans.sale_order_ids:
                tx_order = trans.sale_order_ids
            elif hasattr(trans, 'invoice_ids') and trans.invoice_ids:
                tx_order = trans.invoice_ids

            for order in tx_order:
                if self.env.uid:
                    order.with_user(self.env.uid).sudo().message_post(body=_(post_message))
                else:
                    order.with_user(SUPERUSER_ID).sudo().message_post(body=_(post_message))

    def _log_payment_transaction_status_data(self, data):
        '''Status Checking API - Log the message saying the transaction has been
        processed by the acquirer.
        '''
        for trans in self:
            post_message = '''A transaction %s with %s Completed. Related payment response recieved as <br/> 
                    Order ID = %s <br/>
                    Bank Ref No = %s <br/>
                    Order Status = %s <br/>
                    Failure Message = %s <br/>
                    Payment Mode = %s <br/>
                    Status Code = %s <br/>
                    Currency = %s <br/>
                    Amount = %s <br/>''' % (self.reference, self.provider_id.name, data.get('order_no'),
                                            data.get('order_bank_ref_no'), data.get('order_status'),
                                            data.get('error_desc') if data.get('error_desc') else None,
                                            data.get('order_card_name'), data.get('status'), data.get('order_currncy'),
                                            data.get('order_amt'))
            tx_order = []
            if hasattr(trans, 'sale_order_ids') and trans.sale_order_ids:
                tx_order = trans.sale_order_ids
            elif hasattr(trans, 'invoice_ids') and trans.invoice_ids:
                tx_order = trans.invoice_ids
            for order in tx_order:
                if self.env.uid:
                    order.with_user(self.env.uid).sudo().message_post(body=_(post_message))
                else:
                    order.with_user(SUPERUSER_ID).sudo().message_post(body=_(post_message))

    def encrypt(self, plainText, workingKey):
        iv = b'\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f'
        plainText = self.pad(plainText)
        encDigest = hashlib.md5()
        encDigest.update(workingKey.encode('utf-8'))
        enc_cipher = AES.new(encDigest.digest(), AES.MODE_CBC, iv)
        encryptedText = enc_cipher.encrypt(plainText.encode('utf-8'))
        encryptedString = encryptedText.hex()
        return encryptedString

    def pad(self, data):
        length = 16 - (len(data) % 16)
        data += chr(length) * length
        return data

    def decrypt(self, cipherText, workingKey):
        iv = b'\x00\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x0d\x0e\x0f'
        decDigest = hashlib.md5()
        decDigest.update(workingKey.encode('utf-8'))
        encryptedText = bytes.fromhex(cipherText)
        dec_cipher = AES.new(decDigest.digest(), AES.MODE_CBC, iv)
        decryptedText = dec_cipher.decrypt(encryptedText)
        return unpad(decryptedText, AES.block_size).decode('utf-8')

    def check_ccavenue_status_check_cron(self):
        transactions = self.search([('state', 'in', ['draft', 'pending'])])
        for rec in transactions:
            rec.check_ccavenue_status_check()

    def check_ccavenue_status_check(self):
        for rec in self:
            if rec.state in ['draft', 'pending']:
                access_code = rec.provider_id.access_code
                working_key = rec.provider_id.working_key
                url = "https://login.ccavenue.ae/apis/servlet/DoWebTrans"
                if rec.reference:
                    values = {"order_no": rec.reference}

                else:
                    values = {"reference_no": rec.provider_reference}
                encryptedtext = self.encrypt(str(values), working_key)
                payload = {
                    'enc_request': encryptedtext,
                    'access_code': access_code,
                    'command': 'orderStatusTracker',
                    'request_type': 'JSON',
                    'response_type': 'JSON',
                }
                response = requests.post(url, data=payload,
                                         headers={'Content-Type': 'application/x-www-form-urlencoded'})
                response_str = response.content.decode('utf-8')
                _logger.info('ccavenue: raw response :- %s', response_str)
                enc_response = response_str.split('&')[1].split('=')[1]
                success = self.decrypt(str(enc_response), working_key)
                result = json.loads(success)
                result = result.get('Order_Status_Result')
                _logger.info('ccavenue: json response :- %s', result)
                if result and result.get('status') == 0:
                    self._log_payment_transaction_status_data(result)
                    rec.update({'ccavenue_status': result.get('order_status')})
                    if result.get('order_status') in ['Shipped', 'Success']:
                        rec.state = 'done'
                        journal = rec.env['account.journal'].search([
                            ('type', '=', 'bank'),
                            ('inbound_payment_method_line_ids.payment_method_id.name', '=', 'CCAvenue')
                        ], limit=1)

                        for sale in rec.sale_order_ids:
                            if sale.state != 'sale':
                                sale.action_confirm()

                            invoice = sale.invoice_ids.filtered(lambda inv: inv.state == 'posted')
                            invoice = invoice[0] if invoice else None
                            payment = sale.payment_id

                            if not payment and invoice:
                                payment = rec.env['account.payment'].search([
                                    ('state', '=', 'posted'),
                                    ('partner_id', '=', invoice.partner_id.id),
                                    ('reconciled_invoice_ids', 'in', invoice.id)
                                ], limit=1)
                                payment_sale = rec.env['account.payment'].search([
                                    ('ref', '=', sale.name)
                                ], limit=1)
                                if payment:
                                    sale.payment_id = payment.id

                            if not payment:
                                payment_vals = {
                                    'payment_type': 'inbound',
                                    'partner_type': 'customer',
                                    'partner_id': sale.partner_id.id,
                                    'amount': sale.amount_total,
                                    'journal_id': journal.id if journal else False,
                                    'date': fields.Date.today(),
                                    'ref': sale.name,
                                    'user_id': self.env.uid,
                                }
                                payment = rec.env['account.payment'].create(payment_vals)

                                sale.payment_id = payment.id
                                payment.action_post()
                            if not invoice:
                                invoice = sale._create_invoices()
                                invoice.action_post()

                            if payment and invoice:
                                lines_to_reconcile = (payment.line_ids + invoice.line_ids).filtered(
                                    lambda line: line.account_id == invoice.line_ids.mapped('account_id').filtered(
                                        lambda x: x.account_type == 'asset_receivable') and not line.reconciled
                                )

                                lines_to_reconcile.reconcile()
                    elif result.get('order_status') in ['Aborted', 'Auto-Cancelled', 'Cancelled', 'Unsuccessful']:
                        rec._set_canceled()
                    elif result.get('order_status') == 'Awaited':
                        rec._set_pending()
                    else:
                        _logger.info('ccavenue: returned from the ccavenue with status %s', result.get('order_status'))
                else:
                    _logger.info(
                        'ccavenue: returned from the ccavenue with status %s. Error description : %s. Error code : %s',
                        result.get('order_status'), result.get('error_desc'), result.get('error_code'))

    def check_ccavenue_status_check_new(self):
        for rec in self:
            if rec.state in ['draft', 'pending', 'done']:
                access_code = rec.provider_id.access_code
                working_key = rec.provider_id.working_key

                url = "https://login.ccavenue.ae/apis/servlet/DoWebTrans"
                if rec.provider_reference:
                    values = {"reference_no": rec.provider_reference}

                else:
                    values = {"order_no": rec.reference}
                encryptedtext = self.encrypt(str(values), working_key)
                payload = {
                    'enc_request': encryptedtext,
                    'access_code': access_code,
                    'command': 'orderStatusTracker',
                    'request_type': 'JSON',
                    'response_type': 'JSON',
                }
                response = requests.post(url, data=payload,
                                         headers={'Content-Type': 'application/x-www-form-urlencoded'})
                response_str = response.content.decode('utf-8')
                _logger.info('ccavenue: raw response :- %s', response_str)
                enc_response = response_str.split('&')[1].split('=')[1]
                success = self.decrypt(str(enc_response), working_key)
                result = json.loads(success)
                result = result.get('Order_Status_Result')
                _logger.info('ccavenue: json response :- %s', result)
                if result and result.get('status') == 0:
                    self._log_payment_transaction_status_data(result)
                    rec.update({'ccavenue_status': result.get('order_status')})
                    if result.get('order_status') in ['Shipped', 'Success']:
                        rec._set_done()
                        rec.post_process_payment_concile()
                    elif result.get('order_status') in ['Aborted', 'Auto-Cancelled', 'Cancelled', 'Unsuccessful']:
                        rec._set_canceled()
                    elif result.get('order_status') == 'Awaited':
                        rec._set_pending()
                    else:
                        _logger.info('ccavenue: returned from the ccavenue with status %s', result.get('order_status'))
                else:
                    _logger.info(
                        'ccavenue: returned from the ccavenue with status %s. Error description : %s. Error code : %s',
                        result.get('order_status'), result.get('error_desc'), result.get('error_code'))

    def post_process_payment_concile(self):
        for rec in self:
            if (rec.state == 'done') and (not rec.is_post_processed):
                rec._finalize_post_processing()
