# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import Warning, UserError, ValidationError


class TypeOfSales(models.Model):
    _name = 'sale.type'
    _description = "Type Of Sales"

    name = fields.Char(string="Name", required=True)
    journal_id = fields.Many2one('account.journal', string="Journal", required=True)


class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'

    def _create_invoices(self, grouped=False, final=False, date=None):
        res = super(SaleOrderInherit, self)._create_invoices()
        # res.journal_id = self.type_of_sale_id.journal_id.id
        for line in res.invoice_line_ids:
            if line.company_id.dunlop:
                line.account_id = self.partner_id.business_group_id.sales_revenue_acc_id.id
        return res


class SaleAdvancePaymentInvInherit(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def _create_invoices(self, sale_orders):
        self.ensure_one()
        if self.advance_payment_method == 'delivered':
            return sale_orders._create_invoices(final=self.deduct_down_payments)
        else:
            self.sale_order_ids.ensure_one()
            self = self.with_company(self.company_id)
            order = self.sale_order_ids

            # Create deposit product if necessary
            if not self.product_id:
                self.product_id = self.env['product.product'].create(
                    self._prepare_down_payment_product_values()
                )
                self.env['ir.config_parameter'].sudo().set_param(
                    'sale.default_deposit_product_id', self.product_id.id)

            # Create down payment section if necessary
            if not any(line.display_type and line.is_downpayment for line in order.order_line):
                self.env['sale.order.line'].create(
                    self._prepare_down_payment_section_values(order)
                )

            down_payment_so_line = self.env['sale.order.line'].create(
                self._prepare_so_line_values(order)
            )

            invoice = self.env['account.move'].sudo().create(
                self._prepare_invoice_values(order, down_payment_so_line)
            ).with_user(self.env.uid)  # Unsudo the invoice after creation
            # invoice.journal_id = order.type_of_sale_id.journal_id.id
            for line in invoice.invoice_line_ids:
                if line.company_id.dunlop:
                    line.account_id = order.partner_id.business_group_id.sales_revenue_acc_id.id
                # line.account_id = order.type_of_sale_id.journal_id.default_account_id.id
            invoice.message_post_with_view(
                'mail.message_origin_link',
                values={'self': invoice, 'origin': order},
                subtype_id=self.env.ref('mail.mt_note').id)

            return invoice
