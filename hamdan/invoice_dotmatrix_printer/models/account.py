# -*- coding: utf-8 -*-
import base64

from odoo import api, fields, models
import logging
import dateutil.parser


_logger = logging.getLogger(__name__)

class AccountDotmatrixReceipt(models.TransientModel):
    _name = 'account.dotmatrix.receipt'

    name = fields.Char("Test")
    move_id = fields.Many2one('account.move', string='Move')

    def print_new_receipt1(self):
        data, data_format = self.env.ref('invoice_dotmatrix_printer.account_dotmatrix_text')._render([self.move_id.id],
                                                                                                     {
                                                                                                         'object': self.move_id})
        values = {
            'name': "Account Dotmatrix.txt",
            'res_model': 'ir.ui.view',
            'res_id': False,
            'type': 'binary',
            'public': True,
            'datas': base64.encodebytes(data),
        }
        # Using your data create as attachment.
        attachment_id = self.env['ir.attachment'].sudo().create(values)
        # Prepare your download URL
        download_url = '/web/content/' + str(attachment_id.id) + '?download=True'
        base_url = self.env['ir.config_parameter'].get_param('web.base.url')
        # Return so it will download in your system
        return {
            "type": "ir.actions.act_url",
            "url": str(base_url) + str(download_url),
            "target": "new",
        }


class AccountMove(models.Model):
    _inherit = "account.move"

    def print_new_receipt(self):
        data = self.env['ir.ui.view']._render_template("invoice_dotmatrix_printer.template_dotmatrix_ai",
                                                       {'object': self})
        view_id = self.env.ref('invoice_dotmatrix_printer.account_dotmatrix_receipt_form').id
        res = {
            "name": data,
            "move_id": self.id,
        }
        wizard_id = self.env['account.dotmatrix.receipt'].create(res)
        context = self._context.copy()

        return {
            'name': 'Print Receipt',
            'view_type': 'form',
            'view_mode': 'tree',
            'views': [(view_id, 'form')],
            'res_model': 'account.dotmatrix.receipt',
            'view_id': view_id,
            'type': 'ir.actions.act_window',
            'res_id': wizard_id.id,
            'target': 'new',
            'context': context,
        }

    def get_char_space(self, chr, ln):
        _logger.info("Print >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> : ", chr)
        if len(chr) < ln:
            return chr.ljust(ln - len(chr), '*')
        else:
            return chr[:ln]

    def add_space(self, s, n):
        for i in range(0, n):
            s += " "
        return s

    def get_partner_address(self):
        partner_address = []
        heading = ''
        partner_name = ''
        street = ''
        country = ''
        vat = ''
        delivery_street = ''
        zip_tele = ''
        if self.partner_id:
            heading += 'Bill To'
            heading = self.add_space(heading, (69 - len(heading)))
            heading += 'Ship To'
            partner_address.append(heading)
            partner_name += self.partner_id.name[:60] if self.partner_id.name else '-'
            partner_name = self.add_space(partner_name, (69 - len(partner_name)))
            partner_name += self.partner_shipping_id.name[:50] if self.partner_shipping_id.name else self.partner_id.name[:50] if self.partner_id.name else '-'
            partner_address.append(partner_name)
            street += (str(self.partner_id.street[:20]) if self.partner_id.street else '-') + "," + (str(self.partner_id.streets2[:20]) if self.partner_id.street2 else '-') + "," + (
                str(self.partner_id.city[:10]) if self.partner_id.city else '-') + "," + (
                          str(self.partner_id.zip[:7]) if self.partner_id.zip else '-')
            partner_shipping_street = street if not self.partner_shipping_id else ''
            street = self.add_space(street, (69 - len(street)))
            if self.partner_shipping_id:
                partner_shipping_street = (str(self.partner_shipping_id.street[:20]) if self.partner_shipping_id.street else '') + "," + (str(
                    self.partner_shipping_id.street2[:20]) if self.partner_shipping_id.street2 else '') + "," + (
                    str(self.partner_shipping_id.city[:10]) if self.partner_shipping_id.city else '') + "-" + str(
                    self.partner_shipping_id.zip[:10]) if self.partner_shipping_id.zip else '-'
            street += partner_shipping_street
            partner_address.append(street)
            partner_state = self.partner_id.state_id.name[:8] if self.partner_id.state_id else ''
            country += (str(partner_state) if partner_state else '-') + "," + (
                str(self.partner_id.country_id.name[:20]) if self.partner_id.country_id else '-')
            partner_shipping_country = country if not self.partner_shipping_id else ''
            country = self.add_space(country, (69 - len(country)))
            if self.partner_shipping_id:
                partner_shipping_country = (str(self.partner_shipping_id.state_id.name[
                                :8]) if self.partner_shipping_id.state_id else '-') + "," + (
                               str(self.partner_shipping_id.country_id.name[
                                   :20]) if self.partner_shipping_id.country_id else '-')
            country += partner_shipping_country
            partner_address.append(country)
            zip_tele = 'ZIP:' + (str(self.partner_id.zip) if self.partner_id.zip else '-') + ',TELE:' + (str(
                self.partner_id.phone) if self.partner_id.phone else '-')
            partner_shipping_zip_tele = zip_tele if not self.partner_shipping_id else ''
            zip_tele = self.add_space(zip_tele, (69 - len(zip_tele)))
            if self.partner_shipping_id:
                partner_shipping_zip_tele = 'ZIP:' + (str(self.partner_shipping_id.zip) if self.partner_shipping_id.zip else '-') + ',TELE:' + (str(
                    self.partner_shipping_id.phone) if self.partner_shipping_id.phone else '-')
            zip_tele += partner_shipping_zip_tele
            partner_address.append(zip_tele)
            # vat += str("TRN:" + self.partner_id.vat if self.partner_id.vat else '-')
            # vat = self.add_space(vat, (69 - len(vat)))
            # vat += (str("TRN:" + self.partner_shipping_id.vat if self.partner_shipping_id.vat else '-'))
            # partner_address.append(vat)
            return partner_address


    def set_header_line(self, position):
        data = ''
        # data = self.add_space(data, 10)
            # data = self.add_space(data, (47 - (len_zip + len_phone)))
            # data = self.add_space(data, (58-len(self.invoice_user_id.partner_id.name if self.invoice_user_id.partner_id else '')))
        if position == 'header_line_5':
            data += str(self.currency_id.amount_to_text(self.amount_total))
            data = self.add_space(data, (100 - len(str(self.currency_id.amount_to_text(self.amount_total)))))
        return data

    def set_data_header(self, position):
        data = ''
        data = self.add_space(data, 2)
        schedule_date = ''
        if position == 'header_line_1':
            data += self.name[:15] if self.partner_id.name else ''
            data = self.add_space(data, (15 - len(self.name[:15]) if self.name else 0))
            data += str(self.invoice_date.strftime('%d %b %Y')) if self.invoice_date else ''
            data = self.add_space(data, (17 - len(str(self.invoice_date)) if self.invoice_date else 0))
            if self.picking_id:
                schedule_date = dateutil.parser.parse(str(self.picking_id.scheduled_date)).date()
            data += str(schedule_date.strftime('%d %b %Y')) if self.picking_id.scheduled_date else ''
            data = self.add_space(data, (20 - len(str(schedule_date))))
            data += self.ref[:17] if self.ref else ''
            data = self.add_space(data, (17 - len(self.ref[:17] if self.ref else '')))
            data += str(self.invoice_payment_term_id.name[:22]) if self.invoice_payment_term_id.name else ''
            data = self.add_space(data, (22 - len(str(self.invoice_payment_term_id.name[:22])) if self.invoice_payment_term_id else 22))
            data += str(self.invoice_date_due.strftime('%d %b %Y')) if self.invoice_date_due else ''
            data = self.add_space(data, (15 - len(str(self.invoice_date_due.strftime('%d %b %Y'))) if self.invoice_date_due else 15))
            data += self.invoice_incoterm_id.name[:15] if self.invoice_incoterm_id else ''
            data = self.add_space(data, (17 - len(str(self.invoice_incoterm_id.name[:15])) if self.invoice_incoterm_id else 17))

        return data

    def get_lines_items(self):
        for data in self:
            tot = 0
            for rec in data.invoice_line_ids:
                tot += rec.quantity *rec.price_unit
            discount = tot - data.amount_untaxed
            tabData = []
            lines = []
            leght = len(data.invoice_line_ids)
            doc = {}
            list_count = 0
            last = False
            last_lines = 0
            for index, i in enumerate(range(0, leght, 25), start=1):
                list_count = index
                lines.append(data.invoice_line_ids[i:i + 25])
            for index, line in enumerate(lines, start=1):
                if list_count == index:
                    last = True
                    last_lines = len(line)
                doc = {
                    'last_lines': last_lines,
                    'last': last,
                    'lines': line,
                    'discount': discount,
                    'freight': 0.00,
                }
                tabData.append(doc)
            return tabData

    @api.model_create_multi
    def create(self, vals_list):
        res = super(AccountMove, self).create(vals_list)
        res.invoice_line_ids._sequence_ref()
        return res

    def write(self, vals):
        res=super(AccountMove, self).write(vals)
        self.invoice_line_ids._sequence_ref()
        return res


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    seq_ref = fields.Integer(compute='_sequence_ref')

    @api.depends('move_id')
    def _sequence_ref(self):
        for line in self:
            no = 0
            line.seq_ref = no
            if line.move_id.move_type != 'entry':
                for l in line.move_id.invoice_line_ids:
                    no += 1
                    l.seq_ref = no


    # @api.depends('product_id')
    # def _compute_get_number(self):
    #     self.seq_ref = 0
    #     for invoice in self.mapped('move_id'):
    #         number_sequence = 1
    #         for line in invoice.invoice_line_ids:
    #             line.seq_ref = number_sequence
    #             number_sequence += 1

    def add_space(self, s, n):
        for i in range(0, n):
            s += " "
        return s

    def set_product_line(self):
        data = ''
        data = self.add_space(data, 2)
        data += str(self.seq_ref) if self.seq_ref else ''
        data = self.add_space(data, (5 - len(str(self.seq_ref))))
        data += self.product_id.default_code[:14] if self.product_id.default_code else ''
        data = self.add_space(data, (14 - len(self.product_id.default_code[:14] if self.product_id.default_code else ' ')))
        data += self.product_id.name[:40] if self.product_id.name else ''
        data = self.add_space(data, (40 - len(self.product_id.name[:40] if self.product_id.name else ' ')))
        data += str(self.product_uom_id.name[:5]) if self.product_uom_id else ' '
        data = self.add_space(data, (5 - len((self.product_uom_id.name[:5]) if self.product_uom_id else ' ')))
        qty = self.quantity
        data += str(format(qty, '.2f'))
        data = self.add_space(data, (13 - len(str(format(qty, '.2f')))))
        price_unit = self.price_unit
        data += str(format(price_unit, '.2f'))
        data = self.add_space(data, (12 - len(str(format(price_unit, '.2f')))))
        price_subtotal = self.price_subtotal
        data += str(format(price_subtotal, '.2f'))
        data = self.add_space(data, (12 - len(str(format(price_subtotal, '.2f')))))
        data += str(', '.join(map(lambda x: str(x.amount), self.tax_ids)))
        data = self.add_space(data, (7 - len(str(', '.join(map(lambda x: str(x.amount), self.tax_ids))))))
        vat_amount = self.l10n_ae_vat_amount
        data += str(format(vat_amount, '.2f'))
        data = self.add_space(data, (14 - len(str(format(vat_amount, '.2f')))))
        total = self.price_subtotal + self.l10n_ae_vat_amount
        data += str(format(total, '.2f'))
        data = self.add_space(data, (12 - len(format(total, '.2f'))))
        return data


