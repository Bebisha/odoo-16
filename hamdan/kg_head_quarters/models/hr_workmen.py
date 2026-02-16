from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class WorkmenCompensation(models.Model):
    _name = 'hr.workmen.compensation'
    _description = 'Workmen Compensation'
    _inherit = 'mail.thread'
    _rec_name = 'employee_id'

    name = fields.Char(default="New", copy=False)
    employee_id = fields.Many2one('hr.employee', string='Proposer', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id', string='Company')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    notes = fields.Html(string="Description")
    department_id = fields.Many2one('hr.department', string="Department", related='employee_id.department_id', )
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    work_mobile = fields.Char(string="Mobile", related='employee_id.mobile_phone')
    address_id = fields.Many2one('res.partner', string="Address", related='employee_id.address_id')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    requested_date = fields.Date(string="Requested Date", default=fields.Date.today())
    workmen_line_ids = fields.One2many('workmen.line', 'workmen_id', string="Workmen")
    move_id = fields.Many2one('account.move', string="Journal Entry")

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.workmen.compensation.seq')
        return super(WorkmenCompensation, self).create(vals_list)

    def request_compensation(self):
        """ Action for Requesting Compensation"""
        for rec in self:
            rec.state = 'request'

    def cancel_compensation(self):
        """ Action for cancelling Compensation"""
        for rec in self:
            rec.state = 'cancel'

    def approve_compensation(self):
        """ Action for approving the Compensation Request"""
        for rec in self:
            cr_account_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.wc_cr_account_id')
            deb_account_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.wc_deb_account_id')
            wc_journal_id = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.wc_journal_id')
            if not cr_account_id or not deb_account_id or not wc_journal_id:
                raise ValidationError(_("You must Configure Debit account & Credit account and journal in Workmen Compensation Default Accounts"))
            debit_account_id = int(deb_account_id)
            credit_account_id = int(cr_account_id)
            journal_id = int(wc_journal_id)
            debit_lines = []
            credit_lines = []
            for wc in rec.workmen_line_ids:
                total_amt = wc.total
                debit_vals = {
                    'name': 'Workmen Compensation' + '' + wc.department_id.name,
                    'account_id': debit_account_id,
                    'journal_id': journal_id,
                    'date': fields.date.today(),
                    'debit': total_amt > 0.0 and total_amt or 0.0,
                    'credit': total_amt < 0.0 and -total_amt or 0.0,

                }
                credit_vals = {
                    'name': 'Workmen Compensation' + '' + wc.department_id.name,
                    'account_id': credit_account_id,
                    'journal_id': journal_id,
                    'date': fields.date.today(),
                    'debit': total_amt < 0.0 and -total_amt or 0.0,
                    'credit': total_amt > 0.0 and total_amt or 0.0,

                }
                debit_lines.append((0, 0, debit_vals))
                credit_lines.append((0, 0, credit_vals))
            vals = {
                'name': 'Workmen Compensation - ' + ' ' + rec.name,
                # 'narration': wc.department_id.name,
                # 'ref': wc.department_id.name,
                'journal_id': journal_id,
                'date': fields.date.today(),
                'line_ids': debit_lines + credit_lines
            }
            move = self.env['account.move'].create(vals)
            rec.move_id = move.id
            rec.state = 'validate'

    def reject_compensation(self):
        """ Action for rejecting request"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'


class EmployeeLine(models.Model):
    _name = 'workmen.line'
    _description = 'Employee Line'

    workmen_id = fields.Many2one('hr.workmen.compensation')
    department_id = fields.Many2one('hr.department', string="Department", )
    no_employee = fields.Integer(string="No of Employees")
    basic_salary = fields.Monetary(string="Basic Salary")
    total = fields.Monetary(string="Total")
    premium = fields.Monetary(string="Premium")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    company_id = fields.Many2one('res.company', string='Company',
                                 required=True, readonly=True,
                                 default=lambda self: self.env.company)
    move_id = fields.Many2one('account.move')
