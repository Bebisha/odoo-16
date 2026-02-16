from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class JournalVoucherWizard(models.TransientModel):
    """Journal Voucher wizard."""

    _name = 'journal.voucher.report.wizard'
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    journal = fields.Many2one('account.journal', string='Journals')

    def button_journal_voucher_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

        vals = []
        account_move_line_id = self.env['account.move.line'].search(
            [('date', '>=', self.date_from), ('date', '<=', self.date_to),
             ('parent_state', '=', 'posted'), ('journal_id', '=', self.journal.id)], order='date asc')
        if account_move_line_id:
            for data in account_move_line_id:
                journal_date = data.date
                journal_number = data.move_name
                account_code = data.account_id.code
                account_name = data.account_id.name
                debit = data.debit
                credit = data.credit

                aml_vals = {
                    'journal_date': journal_date,
                    'journal_number': journal_number,
                    'account_code': account_code,
                    'account_name': account_name,
                    'debit': debit,
                    'credit': credit,
                }
                vals.append(aml_vals)
        else:
            raise UserError(_('No Data In This Date Range'))

        data = {
            'form_data': self.read()[0],
            'values': vals,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'journal_name': self.journal.name,
            'journal_code': self.journal.code,
            'company_name': self.company_id.name,
        }
        return self.env.ref('kg_indiaclub_accounting.action_journal_voucher_report').report_action(self, data=data)
