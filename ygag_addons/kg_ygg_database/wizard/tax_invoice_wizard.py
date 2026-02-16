import base64
from datetime import date

import pymssql
from mysql import connector
import psycopg2.extensions
import logging

from odoo.exceptions import UserError
from odoo.http import request
from odoo.tools import float_repr

logger = logging.getLogger(__name__)
from odoo import fields, models, _, api


class TaxInvoiceWizard(models.TransientModel):
    """Tax Invoice Report wizard."""

    _name = 'tax.invoice.wizard'
    _description = 'Tax Report Wizard'

    invoice_type = fields.Selection([('itemized', 'Itemized Invoice'),('summarized', 'Summarized Invoice')], string='Invoice Type', required=True, default='summarized')
    description = fields.Text(string='Description')
    inv_number = fields.Char(string='Invoice #')
    po_number = fields.Char(string='PO Number')
    inv_date = fields.Datetime(string='Invoice Date', default=fields.Datetime.now)
    due_date = fields.Date(string='Due Date', default=fields.Datetime.now)
    delivery_date = fields.Date(string='Delivery Date', default=fields.Datetime.now)
    move_ids = fields.Many2many('account.move', string="Moves")
    payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string="Payment Terms",
        store=True, readonly=False, check_company=True,
        # Unrequired company
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.company, string='Company')
    discount_type = fields.Selection([('percent', 'Percentage'), ('amount', 'Amount')], string='Discount type',
                                     default='percent')
    discount_rate = fields.Float('Discount Rate')

    def convert_amount(self, source_cur, amount, partner):
        converted_amount = partner.base_currency_id._convert(amount, source_cur, self.env.company, date.today())
        return converted_amount

    def print_invoice(self):
        moves = self.move_ids
        partners = moves.mapped('partner_id') or moves.mapped('bill_partner_id')
        if len(partners) > 1:
            raise UserError(_("Please select the same customer invoices!"))

        data = {
            'partner_id': partners.id,
            'inv_number': self.inv_number,
            'po_number': self.po_number,
            'inv_date': self.inv_date,
            'date_inv_date': self.inv_date.date(),
            'due_date': self.due_date,
            'delivery_date': self.delivery_date,
            'discount_type': self.discount_type,
            'discount_rate': self.discount_rate,
            'payment_term_id': self.payment_term_id.name,
            'company_id': self.company_id.id,
        }

        qty, sub_total, vals = 0, 0, []
        vat_amount = 0
        len_moves = len(moves)

        for mov in moves:
            if mov.move_type != 'entry':
                qty += sum(mov.invoice_line_ids.mapped('quantity'))
                if self.invoice_type != 'itemized':
                    for line in mov.invoice_line_ids:
                        sub_total += self.convert_amount(line.currency_id, line.price_subtotal, partners)
                # sub_total += sum(mov.mapped('amount_untaxed_signed'))
                vat_amount += sum(mov.mapped('amount_tax_signed'))
                line_qty = 0
                subtot = 0
                if self.invoice_type == 'itemized':
                    if mov.reward_order_ids:
                        for r in mov.reward_order_ids:
                            rl_qty = 0
                            rl_tot = 0
                            for rl in r.order_lines:
                                rl_qty += rl.product_qty
                                rl_tot += rl.currency_id._convert(rl.sub_total, r.customer_id.base_currency_id,
                                                           self.env.company, date.today())
                                # subtot += rl_tot
                            move_name = str(r.ygg_record_id)
                            vals.append({
                                'description': move_name + ' - ' + str(r.created_on.date()),
                                'quantity': rl_qty,
                                'unit_price': '',
                                'sub_total': rl_tot
                            })
                            sub_total += rl_tot
                            if self.discount_type == 'percent':
                                discount_amount = rl_tot * (self.discount_rate / 100)
                            else:
                                tot_discount_amount = self.discount_rate / len_moves
                                discount_amount = tot_discount_amount / len(mov.reward_order_ids)
                            if discount_amount:
                                vals.append({
                                    'description': 'Discount',
                                    'quantity': '',
                                    'unit_price': '',
                                    'sub_total': discount_amount
                                })
                    elif mov.my_reward_order_ids:
                        for r in mov.my_reward_order_ids:
                            rl_qty = 0
                            rl_tot = 0
                            for rl in r.order_lines:
                                rl_qty += rl.product_qty
                                rl_tot += rl.currency_id._convert(rl.sub_total, r.customer_id.base_currency_id,
                                                           self.env.company, date.today())
                                # subtot += rl_tot
                            move_name = str(r.ygg_record_id)
                            vals.append({
                                'description': move_name + ' - ' + str(r.created_on.date()),
                                'quantity': rl_qty,
                                'unit_price': '',
                                'sub_total': rl_tot
                            })
                            sub_total += rl_tot
                            if self.discount_type == 'percent':
                                discount_amount = rl_tot * (self.discount_rate / 100)
                            else:
                                tot_discount_amount = self.discount_rate / len_moves
                                discount_amount = tot_discount_amount / len(mov.reward_order_ids)
                            if discount_amount:
                                vals.append({
                                    'description': 'Discount',
                                    'quantity': '',
                                    'unit_price': '',
                                    'sub_total': discount_amount
                                })
                    elif mov.legacy_order_ids:

                        for r in mov.legacy_order_ids:
                            rl_qty = 0
                            rl_tot = 0
                            count = 1
                            for rl in r.legacy_order_lines:
                                rl_qty += count
                                count+=1
                                rl_tot += rl.currency_id._convert(rl.amount_in_currency, r.customer_id.base_currency_id,
                                                           self.env.company, date.today())
                                # discount_amount += rl.currency_id._convert(rl.discounted_amount, r.customer_id.base_currency_id,
                                #                            self.env.company, date.today())

                            if self.discount_type == 'percent':
                                discount_amount = rl_tot * (self.discount_rate / 100)
                            else:
                                tot_discount_amount = self.discount_rate / len_moves
                                discount_amount = tot_discount_amount / len(mov.legacy_order_ids)

                            # rl_tot += discount_amount
                                # subtot += rl_tot
                            move_name = str(r.ygg_record_id)
                            vals.append({
                                'description': move_name + ' - ' + str(r.date_purchased.date()),
                                'quantity': rl_qty,
                                'unit_price': '',
                                'sub_total': rl_tot
                            })
                            sub_total += rl_tot
                            # if self.discount_type == 'percent':
                            #     discount_amount = rl_tot * (self.discount_rate / 100)
                            # else:
                            #     tot_discount_amount = self.discount_rate / len_moves
                            #     discount_amount = tot_discount_amount / len(mov.reward_order_ids)
                            # if discount_amount:
                            #     vals.append({
                            #         'description': 'Discount',
                            #         'quantity': '',
                            #         'unit_price': '',
                            #         'sub_total': discount_amount
                            #     })
                            if discount_amount:
                                vals.append({
                                    'description': 'Discount',
                                    'quantity': '',
                                    'unit_price': '',
                                    'sub_total': discount_amount
                                })
                    elif mov.ecom_order_ids:
                        for r in mov.ecom_order_ids:
                            rl_qty = 0
                            rl_tot = 0
                            for rl in r.line_ids:
                                rl_qty += rl.quantity
                                rl_tot += rl.currency_id._convert(rl.line_price_incl_tax, r.retailer_id.base_currency_id,
                                                           self.env.company, date.today())
                                # subtot += rl_tot
                            move_name = str(r.ygg_record_id)
                            vals.append({
                                'description': move_name + ' - ' + str(r.created_on.date()),
                                'quantity': rl_qty,
                                'unit_price': '',
                                'sub_total': rl_tot
                            })
                            sub_total += rl_tot
                            if self.discount_type == 'percent':
                                discount_amount = rl_tot * (self.discount_rate / 100)
                            else:
                                tot_discount_amount = self.discount_rate / len_moves
                                discount_amount = tot_discount_amount / len(mov.reward_order_ids)
                            if discount_amount:
                                vals.append({
                                    'description': 'Discount',
                                    'quantity': '',
                                    'unit_price': '',
                                    'sub_total': discount_amount
                                })
                    else:
                        move_name = [mov.ygg_record_id]
                        for line in mov.invoice_line_ids:
                            line_qty += line.quantity
                            subtot += self.convert_amount(line.currency_id, line.price_subtotal, partners)

                        vals.append({
                            'description':  ",".join(move_name) +' - '+ str(mov.date),
                            'quantity': line_qty,
                            'unit_price': '',
                            'sub_total': subtot
                        })
                        sub_total += subtot
                        if self.discount_type == 'percent':
                            discount_amount = subtot * (self.discount_rate / 100)
                        else:
                            discount_amount = self.discount_rate/len_moves

                        if discount_amount:
                            vals.append({
                                'description': 'Discount',
                                'quantity': '',
                                'unit_price': '',
                                'sub_total': discount_amount
                            })
            else:
                qty += 1
                if self.invoice_type != 'itemized':
                    sub_total += mov.inv_total
                subtot = 0
                if self.invoice_type == 'itemized':
                    if mov.reward_order_ids:
                        if mov.reward_order_ids:
                            for r in mov.reward_order_ids:
                                rl_qty = 0
                                rl_tot = 0
                                for rl in r.order_lines:
                                    rl_qty += rl.product_qty
                                    rl_tot += rl.currency_id._convert(rl.sub_total, r.customer_id.base_currency_id,
                                                           self.env.company, date.today())
                                move_name = str(r.ygg_record_id)
                                vals.append({
                                    'description': move_name + ' - ' + str(r.created_on.date()),
                                    'quantity': rl_qty,
                                    'unit_price': '',
                                    'sub_total': rl_tot
                                })
                                sub_total += rl_tot
                                if self.discount_type == 'percent':
                                    discount_amount = rl_tot * (self.discount_rate / 100)
                                else:
                                    tot_discount_amount = self.discount_rate / len_moves
                                    discount_amount = tot_discount_amount / len(mov.reward_order_ids)
                                if discount_amount:
                                    vals.append({
                                        'description': 'Discount',
                                        'quantity': '',
                                        'unit_price': '',
                                        'sub_total': discount_amount
                                    })
                    else:
                        if mov.ygg_topup_id or mov.ygg_payment_id:
                            move_name = ['Topup Product']
                        else:
                            move_name = [mov.name]

                        subtot += self.convert_amount(request.env.company.currency_id, mov.inv_total, partners)
                        vals.append({
                            'description':  ",".join(move_name),
                            'quantity': 1,
                            'unit_price': '',
                            'sub_total': subtot
                        })
                        sub_total += subtot
                        if self.discount_type == 'percent':
                            discount_amount = subtot * (self.discount_rate / 100)
                        else:
                            discount_amount = self.discount_rate/len_moves
                        if discount_amount:
                            vals.append({
                                'description': 'Discount',
                                'quantity': '',
                                'unit_price': '',
                                'sub_total': discount_amount
                            })
        vat_amount = self.convert_amount(request.env.company.currency_id, vat_amount, partners)
        if self.discount_type == 'percent':
            discount_amount = sub_total * (self.discount_rate/100)
        else:
            discount_amount = self.discount_rate
        if self.invoice_type == 'summarized':
            data.update({
                'description': self.description,
                'quantity': qty,
                'unit_price': '',
                'sub_total': sub_total,
                'total': (sub_total - discount_amount) + vat_amount,
                'vat_amount': vat_amount,
                'dis_amount': discount_amount,
            })
            report_action = 'kg_ygg_database.action_summarized_report_ygg_tax_invoice'
        else:
            data.update({
                'lines': vals,
                'sub_total': (sub_total - discount_amount) + vat_amount,
                'unit_price': '',
                'vat_amount': vat_amount,
                'dis_amount': discount_amount
            })
            report_action = 'kg_ygg_database.action_itemized_report_ygg_tax_invoice'

        qr_code = self.generate_qr(((sub_total - discount_amount) + vat_amount), vat_amount, data['inv_date'])

        data['qr_code'] = qr_code

        return self.env.ref(report_action).report_action(moves, data=data)

    def generate_qr(self, subtotal, vat_amount, invoice_date):
        def get_qr_encoding(tag, field):
            company_name_byte_array = field.encode()
            company_name_tag_encoding = tag.to_bytes(length=1, byteorder='big')
            company_name_length_encoding = len(company_name_byte_array).to_bytes(length=1, byteorder='big')
            return company_name_tag_encoding + company_name_length_encoding + company_name_byte_array

        qr_code_str = ''
        if invoice_date and self.env.company.vat:
            seller_name_enc = get_qr_encoding(1, self.env.company.display_name)
            company_vat_enc = get_qr_encoding(2, self.env.company.vat)
            time_sa = fields.Datetime.context_timestamp(self.with_context(tz='Asia/Riyadh'), invoice_date)
            timestamp_enc = get_qr_encoding(3, time_sa.isoformat())
            invoice_total_enc = get_qr_encoding(4, float_repr(abs(subtotal), 2))
            total_vat_enc = get_qr_encoding(5, float_repr(abs(vat_amount), 2))
            str_to_encode = seller_name_enc + company_vat_enc + timestamp_enc + invoice_total_enc + total_vat_enc
            qr_code_str = base64.b64encode(str_to_encode).decode()
        return qr_code_str

