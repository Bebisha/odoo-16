# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo import exceptions, _
from odoo.exceptions import Warning



class replace_agreement_check_wizard(models.TransientModel):
    _name = 'replace.agreement.check.wizard'
    _description = 'replace.agreement.check.wizard'

    no_of_cheques = fields.Integer(string="No.of Cheques", default=1)
    wizard_line = fields.One2many('replace.agreement.check.wizard.line', 'wizard_id', string="Wizard Line")
    payment_id = fields.Many2one('property.agree.payment', string="Cheque")
    cheque_value = fields.Float('Value')

    def generate_line(self):
        cheque_obj = self.payment_id
        lines = self.wizard_line
        if lines:
            raise ValidationError("Already splitting is done")

        date = cheque_obj.date
        journal_id = cheque_obj.journal_id and cheque_obj.journal_id.id
        amount = cheque_obj.amount
        cont_id = cheque_obj.agree_id and cheque_obj.agree_id.id
        submit = cheque_obj.submit
        partner_id = cheque_obj.partner_id and cheque_obj.partner_id.id
        no_of_split = self.no_of_cheques
        if no_of_split <= 0:
            raise ValidationError("Invalid Input")
        for i in range(0, no_of_split):
            self.env['replace.agreement.check.wizard.line'].create(
                {'wizard_id': self.id, 'name': '0000', 'date': date, 'amount': amount / no_of_split,
                 'agree_id': cont_id, 'submit': submit, 'partner_id': partner_id, 'journal_id': journal_id, })

        return {
            'name': _('Replace Cheque'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'replace.agreement.check.wizard',
            'res_id': self.id,
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def confirm(self):
        lines = self.wizard_line
        if not lines:
            raise ValidationError("no lines found")

        payment_id = self.payment_id
        old_name = payment_id.name + '(replaced)'
        self.payment_id.name = old_name
        self.payment_id.od_state = 'replaced'

        for line in lines:
            vals = {'agree_id': self.payment_id and self.payment_id.agree_id.id,
                    'amount': line.amount,
                    'date': line.date,
                    'journal_id': line.journal_id and line.journal_id.id,
                    'partner_id': self.payment_id and self.payment_id.partner_id.id,
                    'name': line.name,
                    'submit': self.payment_id and self.payment_id.submit,
                    'deposit': 0}
            self.env['property.agree.payment'].create(vals)


class replace_agreement_check_wizard_line(models.TransientModel):
    _name = 'replace.agreement.check.wizard.line'
    _description = 'replace.agreement.check.wizard.line'
    wizard_id = fields.Many2one('replace.agreement.check.wizard')
    name = fields.Char(string="Number")
    date = fields.Date(string="Date", )
    cust_bank_id = fields.Many2one('property.bank', string="Issue Bank")
    ref = fields.Char(string="Reference")
    journal_id = fields.Many2one('account.journal', string='Journal')
    amount = fields.Float(string="Amount", )
    type = fields.Selection([
        ('deposit', 'Deposit'),
        ('payment', 'Payment'),
        ('commission_paid', 'Commission Paid'),
        ('commission_received', 'Commission Received'),
        ('settlement', 'Settlement'),
    ], string='Status', default='payment')
