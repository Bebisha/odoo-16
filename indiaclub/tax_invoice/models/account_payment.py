from odoo import _, api, fields, models

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    ref_date = fields.Date(string='Reference Date')
    ref_num = fields.Char(string='Reference Number')

class PaymentRegisterWizardKG(models.TransientModel):
    _inherit = 'account.payment.register'

    ref_date = fields.Date(string='Reference Date')
    ref_num = fields.Char(string='Reference Number')

    def _create_payment_vals_from_wizard(self, batch_result):
        res = super(PaymentRegisterWizardKG, self)._create_payment_vals_from_wizard(batch_result)
        payment_vals = {
            'ref_date':self.ref_date,
            'ref_num':self.ref_num,
        }
        res.update(payment_vals)
        return res