# -*- coding: utf-8 -*-
# Powered by Kanak Infosystems LLP.
# © 2020 Kanak Infosystems LLP. (<https://www.kanakinfosystems.com>).

from odoo import models, fields, api
from odoo.http import request
import qrcode
import base64
from io import BytesIO

def generate_qr_code(value):
    qr = qrcode.QRCode(
             version=1,
             error_correction=qrcode.constants.ERROR_CORRECT_L,
             box_size=20,
             border=4)
    qr.add_data(value)
    qr.make(fit=True)
    img = qr.make_image()
    stream = BytesIO()
    img.save(stream, format="PNG")
    qr_img = base64.b64encode(stream.getvalue())
    return qr_img


class AccountMove(models.Model):
    _inherit = 'account.move'

    po_number = fields.Char("PO Number")
    bill_partner_id = fields.Many2one('res.partner', string="Bill To")
    invoice_date = fields.Date('Invoice Date')
    qr_code = fields.Char(string="E-Invoicing QR Data", compute="_compute_qr_code")

    @api.depends('amount_total', 'state', 'amount_tax', 'invoice_date')
    def _compute_qr_code(self):
        def to_byte_array(tvl):
            '''Translate all keys and values into an array of bytes.'''
            values = bytes()
            for k, v in tvl.items():
                val = v.encode('utf-8')
                values += int(k).to_bytes(1, byteorder='big')
                values += len(val).to_bytes(1, byteorder='big')
                values += val  # binascii.hexlify(v.encode('utf-8'))#
            return values

        for invoice in self:
            inv_total = invoice.inv_total
            inv_date = invoice.date
            if not invoice.company_id.vat:
                invoice.qr_code = False
                continue
            if not inv_date:
                invoice.qr_code = False
                continue

            if self.env.company.currency_id.name == 'SAR':
                amount_total = inv_total
                amount_tax = invoice.amount_tax_signed
            elif invoice.currency_id.name == 'SAR':
                amount_total = inv_total
                amount_tax = invoice.amount_tax
            else:
                sar_curr = self.env['res.currency'].search([('name', '=', 'SAR')], limit=1)
                amount_total = self.env.company.currency_id._convert(
                        inv_total, sar_curr, self.env.company, inv_date)
                amount_tax = self.env.company.currency_id._convert(
                        invoice.amount_tax, sar_curr, self.env.company, inv_date)

            tlv_dict = dict()
            tlv_dict[0x01] = invoice.company_id.name
            tlv_dict[0x02] = invoice.company_id.vat
            tlv_dict[0x03] = inv_date.strftime('%Y-%m-%dT%H:%M:%SZ')
            tlv_dict[0x04] = '{:.2f}'.format(amount_total)
            tlv_dict[0x05] = '{:.2f}'.format(amount_tax)
            byte_array = to_byte_array(tlv_dict)
            invoice.qr_code = base64.b64encode(byte_array).decode('utf-8')


