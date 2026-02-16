# -*- coding: utf-8 -*-
# Copyright 2019 Openworx
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html).

import qrcode
import base64
from io import BytesIO
from odoo import models, fields, api
from odoo.tests import Form
from odoo import exceptions, _


class QRCodeInvoice(models.Model):
    _inherit = 'account.move'

    qr_image = fields.Binary("QR Code", compute='generate_qr_codes')

    def generate_qr_codes(self):
        for rec in self:
            if rec.amount_residual:
                account_move_form = Form(
                    self.env['payment.link.wizard'].with_context(active_id=rec.id, active_model='account.move'))
                link = account_move_form.link
                rec.qr_image = generate_qr_code(link)
            else:
                rec.qr_image = False
        # if self.company_id.qr_upi_code:
        #     version = '001'
        # else:
        #     version = '002'
        # code = '1'
        # function = 'SCT'
        # bic = self.company_id.qr_upi_code
        # company = self.company_id.name
        # # iban = self.company_id.iban_qr_number and self.company_id.iban_qr_number.acc_number.replace(' ', '') or ''
        # currency = ''.join([self.currency_id.name, str(self.amount_residual)])
        # reference = self.name
        # service = bic
        # lf = '\n'
        # ibanqr = lf.join([service, version, code, function, bic, company, currency, '', '', reference])
        # if len(ibanqr) > 331:
        #     raise exceptions.except_orm(_('Error'),
        #                                 _('QR code "%s" length %s exceeds 331 bytes') % (ibanqr, len(ibanqr)))
        # self.qr_image = generate_qr_code(ibanqr)


def generate_qr_code(value):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=20,
        border=4,
    )
    qr.add_data(value)
    qr.make(fit=True)
    img = qr.make_image()
    temp = BytesIO()
    img.save(temp, format="PNG")
    qr_img = base64.b64encode(temp.getvalue())
    return qr_img
