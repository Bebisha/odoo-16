from odoo import _, api, fields, models
from datetime import datetime


class AccountPayment(models.Model):
    _name = "account.payment"
    _inherit = ['account.payment']

    # Commented on March 26/2024 for penality product payment workflow

    # def action_post(self):
    #     res = super(AccountPayment, self).action_post()
    #
    #     ''' draft -> posted '''
    #     self.move_id._post(soft=False)
    #     self.filtered(lambda
    #                       pay: pay.is_internal_transfer and not pay.paired_internal_transfer_payment_id)._create_paired_internal_transfer_payment()
    #     mail_template = self.env.ref('account.mail_template_data_payment_receipt')
    #     if mail_template:
    #         for record in self:
    #             mail_template.with_context(is_reminder=True).send_mail(record.id, force_send=True,
    #                                                                    raise_exception=False)
    #     self.is_move_sent = True
    #     return res


class PaymentTransaction(models.Model):
    _inherit = 'payment.transaction'

    def _create_payment(self, **extra_create_values):
        res = super()._create_payment()
        sale = self.sale_order_ids
        # if sale and sale[0].renewal_id:
        #     invoice = sale[0]._create_invoices()
        #     invoice.action_post()
        #     sale[0].renewal_id.write({'account_ids': invoice.ids, 'state': 'invoice'})
        #     (sale[0].payment_id.line_ids + sale[0].invoice_ids.line_ids).filtered(
        #         lambda
        #             line: line.account_id == sale[0].payment_id.destination_account_id and not line.reconciled
        #     ).reconcile()
        #     partner = sale.partner_id
        #     today = datetime.today()
        #     exp_date = datetime(today.year + 1, 3, 31).date()
        #     partner.write({'membership_validity': exp_date, 'active': True, 'status': 'active'
        #                    })
        #     if partner.membership_type_id.is_family:
        #         if partner.child_ids:
        #             for rec in partner.child_ids:
        #                 age_year = rec.age
        #                 if int(age_year.split(' ')[0]) < 21 or (rec.dependent_type in ('wife', 'husband') and not rec.late):
        #                     rec.write({'active': True, 'status': 'active', 'membership_validity': exp_date})
        #     if sale.renewal_id.partner_ids:
        #         for partner in sale.renewal_id.partner_ids:
        #             partner.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

        return res
