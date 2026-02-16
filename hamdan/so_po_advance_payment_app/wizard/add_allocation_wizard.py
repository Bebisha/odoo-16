from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date


class AddAllocationWizard(models.TransientModel):
    _name = 'add.allocation.wizard'
    _description = "Add allocation"

    partner_id = fields.Many2one('res.partner', string="Partner", readonly=True)
    payment_id = fields.Many2one('account.payment', string="Payment", required=True)
    company_id = fields.Many2one('res.company', string="Company", readonly=True)
    move_id = fields.Many2one('account.move', readonly=True)

    @api.onchange('payment_id')
    def _get_partner_payments(self):
        return {
            'domain': {
                'payment_id': [
                    ('check_advance_payment', '=', True), ('partner_id', '=', self.partner_id.id),
                    ('company_id', '=', self.company_id.id)
                ]
            }
        }

    def payment_add_allocation(self):
        self.ensure_one()
        prepayment_account = self.company_id.adv_account_creditors_id
        if not prepayment_account:
            raise ValidationError(_("The prepayment account is not set in the company configuration."))

        move_vals = {
            'journal_id': self.payment_id.journal_id.id,
            'date': fields.Date.today(),
            'ref': 'Payment Allocation',
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {
                    'account_id': prepayment_account.id,
                    'partner_id': self.partner_id.id,
                    'name': _('Prepayment Allocation'),
                    'debit': 0.0,
                    'credit': self.payment_id.amount,
                }),
                (0, 0, {
                    'account_id': self.move_id.line_ids.filtered(
                        lambda l: l.account_id.account_type == 'liability_payable').account_id.id,
                    'partner_id': self.partner_id.id,
                    'name': _('Prepayment Allocation'),
                    'debit': self.payment_id.amount,
                    'credit': 0.0,
                }),
            ],
        }
        allocation_move = self.env['account.move'].create(move_vals)
        allocation_move.action_post()
        (self.move_id + allocation_move).line_ids \
            .filtered(lambda l: l.account_id.account_type == 'liability_payable') \
            .reconcile()

        # return {
        #     'type': 'ir.actions.act_window',
        #     'res_model': 'account.move',
        #     'view_mode': 'form',
        #     'res_id': allocation_move.id,
        #     'target': 'current',
        # }
