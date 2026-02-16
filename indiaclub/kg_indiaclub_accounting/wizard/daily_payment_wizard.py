from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

class DailyPaymentWizard(models.TransientModel):

    _name = 'daily.payment.report.wizard'
    _description = 'Daily Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    journal = fields.Many2one('account.journal', string='Journals', domain="[('type', 'in', ['bank', 'cash'])]")

    def button_daily_payment_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))
        vals = []
        account_move_line_id = self.env['account.move.line'].search(
            [('date', '>=', self.date_from), ('date', '<=', self.date_to),
             ('parent_state', '=', 'posted'), ('journal_id', '=', self.journal.id)], order='date asc')
        initial_blnc_move = self.env['account.move.line'].search(
            [('date', '<', self.date_from),
             ('parent_state', '=', 'posted'), ('journal_id', '=', self.journal.id)], order='date asc')
        starting_blnc = 0.0
        ending_blnc = 0.0
        if initial_blnc_move:
            starting_blnc = sum(initial_blnc_move.mapped('debit')) - sum(initial_blnc_move.mapped('credit'))
            total_debit_credit = sum(account_move_line_id.mapped('debit')) - sum(
                account_move_line_id.mapped('credit'))
            ending_blnc = starting_blnc + total_debit_credit

        if account_move_line_id:
            for data in account_move_line_id:
                journal_date = data.date
                journal_number = data.move_name
                account_code = data.account_id.code
                # account_name = data.account_id.name
                partner = data.partner_id.name
                account_name = data.name
                debit = data.debit
                credit = data.credit
                aml_vals = {
                    'journal_date': journal_date,
                    'journal_number': journal_number,
                    'partner_id':partner,
                    'account_code': account_code,
                    'account_name': account_name,
                    'debit': debit,
                    'credit': credit,
                    # 'starting_balance':starting_blnc if initial_blnc_move else 0.0,
                    # 'ending_balance':ending_blnc if initial_blnc_move else 0.0,
                }
                vals.append(aml_vals)
        else:
            raise UserError(_('No Data In This Date Range'))

        data = {
            'form_data': self.read()[0],
            'values': vals,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'starting_balance': starting_blnc,
            'ending_balance': ending_blnc,
            'journal_name': self.journal.name,
            'journal_code': self.journal.code,
            'company_name': self.company_id.name,
            'display_currency': self.company_id.currency_id.name,

        }
        return self.env.ref('kg_indiaclub_accounting.action_daily_payment_report').report_action(self, data=data)

