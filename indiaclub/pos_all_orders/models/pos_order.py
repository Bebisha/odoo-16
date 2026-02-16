# -*- coding: utf-8 -*-

from odoo import fields, models, api
from collections import defaultdict


class PosOrder(models.Model):
    _inherit = 'pos.order'

    closing_outlet = fields.Many2one('pos.config', string='Closing Outlet')
    is_transferred = fields.Boolean(string='Transferred Order')

    def data_for_print(self):
        """ Data for printing from All Orders """
        self.ensure_one()
        company = self.company_id
        tax_map = defaultdict(lambda: {'name': '', 'amount': 0.0})
        for line in self.lines:
            taxes = line.tax_ids_after_fiscal_position
            tax_results = taxes.compute_all(
                line.price_unit,
                currency=line.order_id.currency_id,
                quantity=line.qty,
                product=line.product_id,
                partner=line.order_id.partner_id
            )
            for tax in tax_results.get('taxes', []):
                tax_id = tax['id']
                tax_map[tax_id]['name'] = tax['name']
                tax_map[tax_id]['amount'] += tax['amount']

        tax_details = [{'tax': {'id': k}, 'name': v['name'], 'amount': v['amount']} for k, v in tax_map.items()]
        payment_lines = [{
            'name': payment.payment_method_id.name,
            'amount': payment.amount,
            'cid': payment.id,
        } for payment in self.payment_ids]
        data = {
            'order': {
                'id': self.id,
                'name': self.name,
                'vat': self.company_id.vat,
                'company_logo': 'data:image/png;base64,%s' % self.company_id.logo.decode('utf-8') if self.company_id.logo else "",
                'company_name': self.company_id.name,
                'company_street': self.company_id.street,
                'company_street2': self.company_id.street2,
                'company_city': self.company_id.city,
                'company_state': self.company_id.state_id.name,
                'company_country': self.company_id.country_id.name,
                'company_phone': self.company_id.phone,
                'outlet': self.config_id.name,
                'amount_total': self.amount_total,
                'amount_tax': self.amount_tax,
                'amount_paid': self.amount_paid,
                'amount_return': self.amount_return,
                'table': self.table_id.name,
                'customer_count': self.customer_count,
                'cashier': self.employee_id.name if self.employee_id else "",
                'lines': [{
                    'id':line.id,
                    'product': line.product_id.name,
                    'product_uom': line.product_uom_id.name if line.product_uom_id else line.product_id.uom_id.name,
                    'qty': line.qty,
                    'price_unit': line.price_unit,
                    'price_subtotal': line.price_subtotal,
                    'customer_note': line.customer_note,
                } for line in self.lines],
                'date_order': self.date_order,
                'tax_details': tax_details,
                'paymentlines': payment_lines,
                'pos_reference': self.pos_reference,
                'subtotal': self.amount_total - self.amount_tax,
                'partner_name': self.partner_id.name if self.partner_id else "",
                'partner_membership_no': self.partner_id.membership_no if self.partner_id.membership_no else "",
            }
        }
        return data
