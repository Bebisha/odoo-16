import datetime

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError


class HrBankAccChange(models.Model):
    _name = 'hr.bank.acc.change'
    _description = 'Bank Account Change'
    _rec_name = 'employee_id'
    _inherit = ['approval.mixin', 'mail.thread']

    name= fields.Char(default='Bank Account Change')
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                  default=lambda self: self.env.user.employee_id.id, )
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    requesting_date = fields.Date(string="Request Date", default=fields.Date.today())
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    notes = fields.Html(string="Description")
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')
    division_user = fields.Many2one("res.users", store=True, compute='get_users')
    ceo_user = fields.Many2one("res.users", store=True, compute='get_users')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    current_bank_id = fields.Many2one('res.partner.bank', string="Current Bank Account",
                                      required=True)
    current_bank_holder = fields.Many2one('res.partner', string="Account Holder", related='current_bank_id.partner_id')
    current_bank = fields.Many2one('res.bank', string="Bank", related='current_bank_id.bank_id')
    new_bank_id = fields.Many2one('res.partner.bank', string="New Bank Account", required=True)
    new_bank_holder = fields.Many2one('res.partner', string="Account Holder", related='new_bank_id.partner_id')
    new_bank = fields.Many2one('res.bank', string="Bank", related='new_bank_id.bank_id')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Approved '),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    confirm_date = fields.Date('Effect Date')
    effective_date = fields.Date('Effective Date', required=True)
    noc_attachment = fields.Binary('NOC attachment')

    @api.onchange('employee_id', 'current_bank_id')
    def onchange_bank(self):
        if self.employee_id.bank_account_id:
            self.current_bank_id = self.employee_id.bank_account_id.id
        return {
            'domain': {
                'current_bank_id': [
                    ('partner_id', '=', self.employee_id.user_partner_id.id)
                ],
                'new_bank_id': [
                    ('partner_id', '=', self.employee_id.user_partner_id.id),
                    ('id', '!=', self.current_bank_id.id)
                ]
            }
        }

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            if rec.employee_manager_id:
                rec.division_user = rec.employee_manager_id and rec.employee_manager_id.user_id and rec.employee_manager_id.user_id.id or False
            rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            rec.ceo_user = int(get_param('kg_head_quarters.ceo_user'))

    def request_acc_change(self):
        """ Action for Requesting travel ticket"""
        for rec in self:
            rec.state = 'request'
            # if rec.new_bank_id.id:
            #     rec.employee_id.bank_account_id = rec.new_bank_id.id
            #     rec.confirm_date = datetime.date.today()

    def cancel_acc_change(self):
        """ Action for cancelling ticket"""
        for rec in self:
            rec.state = 'cancel'

    def approve_acc_change(self):
        """ Action for approving the Travel Ticket Request of Respectve Department"""
        for rec in self:
            if rec.division_user.id == self.env.user.id:
                rec.state = 'validate'
            else:
                raise ValidationError('Only User assigned for Current Division can approve...')

    def approve_hr_acc_change(self):
        """ Action for Approving Ticket from HR Department"""
        for rec in self:
            if rec.hr_user.id == self.env.user.id:
                rec.state = 'approve_hr'
            else:
                raise ValidationError(_('Only User assigned for HR can approve...'))

    def approve_ceo_acc_change(self):
        """ Action for Approving Ticket from CEO"""
        for rec in self:
            if rec.ceo_user.id == self.env.user.id:
                rec.state = 'approve_ceo'
            else:
                raise ValidationError(_('Only User assigned for CEO can approve...'))

    def reject_acc_change(self):
        """ Action for rejecting ticket"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
            rec.employee_id.bank_account_id = rec.current_bank_id.id
            rec.confirm_date = False

    def bank_account_change(self):
        today = datetime.date.today()
        bank_id = self.search([('state', '=', 'validate')])
        for bank in bank_id:
            if bank.effective_date == today:
                # bank.request_acc_change()
                if bank.new_bank_id.id:
                    bank.employee_id.bank_account_id = bank.new_bank_id.id
                    bank.confirm_date = datetime.date.today()
                    
    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = "Bank Account Change : " + self.env['hr.employee'].browse(
                vals['employee_id']).name
        return super(HrBankAccChange, self).create(vals_list)
