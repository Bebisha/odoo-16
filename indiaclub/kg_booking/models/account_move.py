import uuid
from datetime import timedelta, datetime

from odoo import _, api, fields, models
from odoo.addons.payment import utils as payment_utils
from werkzeug import urls


class AccountMove(models.Model):
    _inherit = 'account.move'


    payment_link = fields.Char(compute='_compute_links')
    is_fine = fields.Boolean('Is Fine', help="If the invoice over the one year time period this will be True",
                             default=False, copy=False)

    def _compute_links(self):
        for payment_link in self:
            related_document = payment_link
            base_url = related_document.get_base_url()  # Don't generate links for the wrong website
            url_params = {
                'reference': urls.url_quote(payment_link.name),
                'amount': payment_link.amount_total,
                'access_token': payment_link._get_access_token(),
            }

            payment_link.payment_link = f'{base_url}/payment/pay?{urls.url_encode(url_params)}'

    def _get_access_token(self):
        for rec in self:
            return payment_utils.generate_access_token(
                self.partner_id.id, self.amount_total, self.currency_id.id
            )

    def _compute_link(self, inv_id):

        for payment_link in self:
            related_document = inv_id
            base_url = related_document.get_base_url()
            url_params = {
                'reference': urls.url_quote(payment_link.name),
                'amount': self.amount_total,
                'access_token': uuid.uuid4(),
            }
            return f'{base_url}/payment/pay?{urls.url_encode(url_params)}'

    def _get_additional_link_values(self):
        """ Return the additional values to append to the payment link.

        Note: self.ensure_one()

        :return: The additional payment link values.
        :rtype: dict
        """

        self.ensure_one()
        return {
            'currency_id': self.currency_id.id,
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
        }

    def action_register_payment(self):
        for invoice in self:
            invoice_date = fields.Date.from_string(invoice.invoice_date)
            today_date = fields.Date.today()

            one_year_later = invoice_date + timedelta(days=365)

            if not invoice.is_fine :
                source_order_booking = invoice.line_ids.sale_line_ids.order_id.booking_id
                if source_order_booking and today_date > one_year_later:
                    warning_wizard = self.env['fine.warning'].create({
                        'message': "You have crossed 1 year without payment. You will be charged a 500 AED fine in your bill.",
                        'invoice_id': invoice.id
                    })
                    return {
                        'name': 'Warning',
                        'view_mode': 'form',
                        'view_id': self.env.ref('kg_booking.fine_warning_form').id,
                        'res_model': 'fine.warning',
                        'res_id': warning_wizard.id,
                        'type': 'ir.actions.act_window',
                        'target': 'new'
                    }
                else:
                    return super(AccountMove, self).action_register_payment()

            else:
                return super(AccountMove, self).action_register_payment()


class AccountPaymentKG(models.Model):
    _inherit = 'account.payment'

    def action_post(self):
        res = super(AccountPaymentKG, self).action_post()
        sale = self.env['sale.order'].search([('payment_id','=',self.id)])
        sale.write({'is_penality_paid':True})
        print('hhhhhhhhhhh')
        if sale.is_penality == True:
            invoice=sale._create_invoices()
            invoice.action_post()
            (sale.payment_id.line_ids + sale.invoice_ids.line_ids).filtered(
                lambda
                    line: line.account_id == sale.payment_id.destination_account_id and not line.reconciled
            ).reconcile()
        return res
