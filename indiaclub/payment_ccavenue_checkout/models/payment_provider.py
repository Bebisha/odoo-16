# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#    See LICENSE file for full copyright and licensing details.
#################################################################################

from odoo.addons.payment_ccavenue_checkout.controllers.main import CCAvenueCheckoutController
from .ccavutil import encrypt, decrypt
from odoo import api, fields, models, _
from werkzeug import urls
import logging
_logger = logging.getLogger(__name__)


APIEND = {'test': 'https://test.ccavenue.com/transaction/transaction.do?command=initiateTransaction',
          'live': 'https://secure.ccavenue.ae/transaction/transaction.do?command=initiateTransaction'}


class PaymentAcquirerCCAvenue(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(selection_add=[('ccavenue_checkout', 'CCAvenue')], ondelete={
                                'ccavenue_checkout': 'set default'})
    merchant_id = fields.Char(
        groups='base.group_user', string='Merchant ID', required_if_provider='ccavenue_checkout', default='1234')
    access_code = fields.Char(
        groups='base.group_user', string='Access Code', required_if_provider='ccavenue_checkout', default='1234')
    working_key = fields.Char(
        groups='base.group_user', string='Working Key', required_if_provider='ccavenue_checkout', default='1234')

    def _ccavenue_action_url(self):
        if self.state == 'test':
            return APIEND.get('test')
        return APIEND.get('live')

    def _return_tx_url(self, encreq):
        api_url = self._ccavenue_action_url()
        return api_url+'&merchant_id='+self.merchant_id + '&encRequest='+encreq+'&access_code='+self.access_code

    def _get_payment_request_data(self, tx_data):
        print('request entered')
        reference = tx_data['reference']
        print(reference,'reefff')
        base_url = self.get_base_url()
        print(base_url,'base_url')
        base_url = str(base_url).replace('http://','https://')
        return_url = f'{urls.url_join(base_url, CCAvenueCheckoutController._checkout_return_url)}' \
            f'?reference={urls.url_quote_plus(reference)}'
        cancel_url = f'{urls.url_join(base_url, CCAvenueCheckoutController._checkout_cancel_url)}' \
            f'?reference={urls.url_quote_plus(reference)}'
        tx_data.update({
            'merchant_id': self.merchant_id,
            'billing_partner_state': tx_data['billing_partner_state'],
            'billing_partner_country': tx_data['billing_partner_country'],
            'order_id': reference,
            'currency': tx_data['currency'],
            'amount': str(tx_data['amount']),
            'redirect_url': return_url,
            'cancel_url': cancel_url,
            'integration_type ': 'iframe_normal',
            'language': 'EN',
        })
        return tx_data

    def _get_encryption_request(self, tx_data):
        merchant_data = 'merchant_id='+tx_data['merchant_id']+'&'+'order_id='+tx_data['order_id'] + '&' + "currency=" + tx_data['currency'] + '&' + 'amount=' + tx_data['amount']+'&'+'redirect_url='+tx_data['redirect_url']+'&'+'cancel_url='+tx_data['cancel_url']+'&'+'language='+tx_data['language']+'&'\
            + 'billing_name='+tx_data['billing_partner_name']+'&'+'billing_address='+tx_data['billing_partner_address']+'&'+'billing_city='+(tx_data['billing_partner_city'] or '')+'&'+'billing_state='+(tx_data['billing_partner_state'] or '')+'&'+'billing_zip='+(tx_data['billing_partner_zip'] or '') + '&'+'billing_country='+tx_data['billing_partner_country']+'&'+'billing_tel='+(tx_data['billing_partner_phone'] or '')+'&'+'billing_email='+(tx_data['billing_partner_email'] or '')+'&'\
            + '&'+'integration_type=iframe_normal'+'&'

        encryption = encrypt(merchant_data, self.working_key)
        return encryption

    def _get_decrypted_response(self, encRes):
        if self.working_key:
            try:
                data = decrypt(encRes, self.working_key)
                return {val.split('=')[0]: val.split('=')[1] for val in data.decode(errors='ignore').split('&') if '=' in val}
            except:
                _logger.info(
                    "############### Issue while decrypting the response ############")
                return {}

    def ccavenue_checkout_form_generate_values(self, values):
        print('enteered')
        self.ensure_one()
        tx_data = self._get_payment_request_data(values)
        enc_req = self._get_encryption_request(tx_data)
        tx_url = self._return_tx_url(enc_req)
        tx_data.update({
            'transaction_url': tx_url,
            'encRequest': enc_req,
            'access_code':self.access_code,
            'command':'initiateTransaction'
        })

        return tx_data
    

