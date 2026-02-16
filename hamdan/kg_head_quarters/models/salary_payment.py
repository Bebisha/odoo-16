from odoo import fields, models, api, tools, _
from datetime import date


class SalaryPayment(models.Model):
    _name = 'salary.payment'
    _description = 'Salary Payment'
    _inherit = 'mail.thread'
    _rec_name = 'name'

    name = fields.Char(string="Salary Payment Name", default="New", readonly=True, help="Name of the salary payment")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    notes = fields.Html(string="Description")
    date = fields.Date(string="Request Date", default=fields.Date.today())
    journal_id = fields.Many2one('account.journal', string="Journal", required=True)
    employee_account_id = fields.Many2one('account.account', string="Credit Account", required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    amount = fields.Monetary(string="Salary Amount", required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confrim'),
        ('cancel', 'Cancelled')
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    debit_account_id = fields.Many2one('account.account', string="Debit Account", required=True)
    user_id = fields.Many2one('res.users', string="Responsible")

    @api.model_create_multi
    def create(self, values):
        for value in values:
            value['name'] = self.env['ir.sequence'].get('salary.payment.seq') or 'New'
        return super(SalaryPayment, self).create(values)

    def confirm(self):
        """Confirm Payment"""

        for rec in self:
            amount = rec.amount
            name = rec.employee_id.name
            reference = rec.name
            journal_id = rec.journal_id.id
            debit_account_id = rec.debit_account_id.id
            credit_account_id = rec.employee_account_id.id
            timenow = date.today()
            debit_vals = {
                'name': name,
                'account_id': debit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount > 0.0 and amount or 0.0,
                'credit': amount < 0.0 and -amount or 0.0,
                'salary_payment_id': rec.id,
            }
            credit_vals = {
                'name': name,
                'account_id': credit_account_id,
                'journal_id': journal_id,
                'date': timenow,
                'debit': amount < 0.0 and -amount or 0.0,
                'credit': amount > 0.0 and amount or 0.0,
                'salary_payment_id': rec.id,
            }
            vals = {
                'name': 'Salary In Cash' + ' ' + name,
                'narration': name,
                'ref': reference,
                'journal_id': journal_id,
                'date': timenow,
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
            }
            move = self.env['account.move'].create(vals)
        self.write({'state': 'confirm'})

    def cancel(self):
        """Cancel Payment"""
        journal_entry = self.env['account.move.line'].search([('salary_payment_id', '=', self.id)]).mapped('move_id')
        journal_entry.filtered(lambda j: j.state == 'posted').button_cancel()
        self.write({'state': 'cancel'})

    def reset_to_draft(self):
        """Reset Payment to Draft"""
        self.write({'state': 'draft'})
