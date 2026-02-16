from odoo import models, fields, api, _
from datetime import date

from odoo.exceptions import UserError, ValidationError


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    narration = fields.Text(string="Narration")
    manual_sequencing = fields.Boolean(string="Manual Numbering")
    check_number = fields.Char(
        string="Check Number",
        store=True,
        readonly=False,
        copy=False,
        compute='_compute_check_number_custom',
        inverse='_inverse_check_number_custom',
        help="The selected journal is configured to print check numbers. If your pre-printed check paper already has numbers "
             "or if the current numbering is wrong, you can change it in the journal configuration page.",
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string="Customer/Vendor",
        store=True, readonly=False, ondelete='restrict',
        compute='_compute_partner_id',
        domain="['|', ('status', '=', 'active'), ('membership_no', '=', False), '|', ('parent_id', '=', False), ('is_company', '=', True)]",
    tracking = True,
    check_company = True)
    check_number_stored = fields.Char(
        string="Check Number Stored")

    @api.onchange('check_number')
    def _onchange_check_number(self):
        for payment in self:
            if payment.manual_sequencing:
                checks = self.env['account.payment'].search([
                    ('journal_id', '=', payment.journal_id.id), ('check_number', '!=', False),
                    ('id', '!=', self.env.context.get('active_id'))
                ])
                existing_checks = checks.mapped('check_number')
                payment.check_number_stored = payment.check_number
                if payment.check_number in existing_checks:
                    raise ValidationError(_(
                        "The check number already exists. Please use a different one.",
                    ))

    @api.depends('journal_id', 'payment_method_code')
    def _compute_check_number_custom(self):
        for pay in self:
            if not pay.manual_sequencing:
                if pay.journal_id.check_manual_sequencing and pay.payment_method_code == 'check_printing':
                    sequence = pay.journal_id.check_sequence_id
                    pay.check_number = sequence.get_next_char(sequence.number_next_actual)
                else:
                    pay.check_number = False

    def _inverse_check_number_custom(self):
        for payment in self:
            if not payment.manual_sequencing:
                if payment.check_number:
                    sequence = payment.journal_id.check_sequence_id.sudo()
                    sequence.padding = len(payment.check_number)

    def action_post(self):
        res = super(AccountPayment, self).action_post()
        for rec in self:
            if rec.manual_sequencing:
                payment_method_check = self.env.ref('account_check_printing.account_payment_method_check')
                for payment in rec.filtered(
                        lambda p: p.payment_method_id == payment_method_check and p.check_manual_sequencing):
                    payment.check_number = payment.check_number_stored
                # payment.write({'check_number': payment.check_number_stored})
        return res


class PaymentRegisterInheritKg(models.TransientModel):
    _inherit = 'account.payment.register'

    narration = fields.Text(string="Narration")
    is_advance_payment = fields.Boolean(string="Is Advance Payment?")

    def _create_payment_vals_from_wizard(self, invoice_ids):
        payment_vals = super(PaymentRegisterInheritKg, self)._create_payment_vals_from_wizard(invoice_ids)
        payment_vals['narration'] = self.narration

        return payment_vals

    def action_create_payments(self):
        payments = self._create_payments()
        # if self.event_id:
        invoice = self.env['account.move'].search([('name', '=', self.communication)], limit=1)
        if invoice.event_id:
            invoice.event_id.write({'payment_ids': [(6, 0, payments.id)]})

        if self._context.get('dont_redirect_to_payments'):
            return True

        action = {
            'name': _('Payments'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'context': {'create': False},
        }
        if len(payments) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': payments.id,
            })
        else:
            action.update({
                'view_mode': 'tree,form',
                'domain': [('id', 'in', payments.ids)],
            })
        return action
