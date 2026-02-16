# -*- coding: utf-8 -*-

from odoo import fields, models, api, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT
from datetime import date, datetime
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import AccessDenied, UserError
from pytz import timezone


class EmployeeTransfer(models.Model):
    _name = 'employee.transfer'
    _description = 'Employee Transfer'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string='Name', help='Give a name to the Transfer',
                       copy=False, default=lambda self: _('New'), readonly=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Employee',
        required=True,
        help='Select the employee you are going to transfer')
    transfer_employee_id = fields.Many2one('hr.employee')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    date = fields.Date(string='Date', default=fields.Date.today(), help="Date")
    company_branch_id = fields.Many2one('res.company', string='Transfer To',
                                        help="Transferring Company",
                                        copy=False, required=True, tracking=True)
    from_company_id = fields.Many2one('res.company', string='Transfer From',
                                      help="Transferring Company", tracking=True,
                                      copy=False)
    state = fields.Selection(
        [('draft', 'Draft'), ('transfer', 'Transferred'), ('pending', 'Pending'),
         ('done', 'Received'), ('reject', 'Rejected'), ('cancel', 'Cancelled'), ],
        string='Status', readonly=True, copy=False, default='draft',
        help=" * The 'Draft' status is used when a transfer is created and unconfirmed Transfer.\n"
             " * The 'Transferred' status is used when the user confirm the transfer. It stays in the open status till the other branch/company receive the employee.\n"
             " * The 'Done' status is set automatically when the employee is Joined/Received.\n"
             " * The 'Cancelled' status is used when user cancel Transfer.")
    company_id = fields.Many2one('res.company', string='Company',
                                 related='employee_id.company_id',
                                 help="Company", store=True, Tracking=True)
    note = fields.Text(string='Internal Notes',
                       help="Specify notes for the transfer if any")
    transferred = fields.Boolean(string='Transferred', copy=False,
                                 default=False, compute='_compute_transferred',
                                 help="Transferred")
    responsible = fields.Many2one('hr.employee', string='Responsible',
                                  default=lambda self: self.env.user,
                                  readonly=False,
                                  help="Responsible person for the transfer")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(copy=False, default=True)
    is_receiving_company = fields.Boolean(compute='_compute_is_receiving_company')
    is_sending_company = fields.Boolean(compute='_compute_is_receiving_company')
    sponsorship_id = fields.Many2one('hr.employee.sponsorship', string='Sponsorship')
    branch_id = fields.Many2one('res.branch', string='Branch')
    effective_date = fields.Date('Effective Date', required=True, Tracking=True)

    def _compute_transferred(self):
        """ function for calculating transfered """
        for rec in self:
            rec.transferred = True if \
                rec.company_branch_id in rec.env.user.company_ids else False

    def _compute_is_receiving_company(self):
        """Set is_receiving_company to True to show the Receive button only for the Transfer To company."""
        for rec in self:
            rec.is_receiving_company = True if rec.company_branch_id == self.env.company else False
            rec.is_sending_company = True if rec.company_id == self.env.company else False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = "Transfer: " + self.env['hr.employee'].browse(
                vals['employee_id']).name
        return super(EmployeeTransfer, self).create(vals_list)

    def action_transfer(self):
        """ Button action for transfering the employee """
        if not self.company_branch_id:
            raise UserError(_(
                'You should select the branch/company.'))
        if self.company_branch_id == self.company_id:
            raise UserError(_(
                'You cannot transfer to the same company.'))
        if self.is_done == False:
            raise UserError(_("Please get the request Approved before Confirmation"))
        self.state = 'transfer'

    def action_receive_employee(self):
        """ function for receiving employee"""
        if self.effective_date <= date.today():
            prev_company = self.employee_id.company_id.name
            contracts = self.env['hr.contract'].sudo().search(
                [('employee_id', '=', self.employee_id.id), ('company_id', '=', self.company_id.id)])
            if self.env.user.company_ids.ids in tuple(self.company_branch_id):
                raise ValidationError(_('You cannot receive the Employee as they are in a Different Company'))
            self.transfer_employee_id = self.employee_id
            emp = self.employee_id.sudo().read(
                ['name', 'private_email', 'gender',
                 'identification_id', 'passport_id', 'sponsorship_id'])[0]
            del emp['id']
            sponsorship = self.employee_id.sponsorship_id
            branch = self.employee_id.branch_id
            emp.update({
                'company_id': self.company_branch_id.id,
                'sponsorship_id': self.sponsorship_id.id,
                'branch_id': self.branch_id.id,
            })
            new_emp = self.env['hr.employee'].sudo().create(emp)
            if self.employee_id.address_home_id:
                self.employee_id.address_home_id.active = False
            # for contract in self.env['hr.contract'].search(
            #         [('employee_id', '=', self.employee_id.id)]):
            #     if contract.date_end and contract.date_start > date.today():
            #         continue
            #     else:
            #         contract.sudo().write({'date_end': date.today().strftime(
            #             DEFAULT_SERVER_DATE_FORMAT)})
            self.employee_id = new_emp
            partner = {
                'name': self.employee_id.name,
                'company_id': self.company_branch_id.id,
            }
            partner_created = self.env['res.partner'].create(partner)
            self.employee_id.sudo().write({'address_home_id': partner_created.id})
            if contracts:
                active_contract_state = ['open', 'probation']
                for contract in contracts:
                    if contract.state in active_contract_state:
                        start_date = date.today()
                    else:
                        start_date = contract.date_start
                    new_emp_contract = self.env['hr.contract'].sudo().create({
                        'name': contract.name,
                        'employee_id': self.employee_id.id,
                        'wage': contract.wage,
                        'hr_responsible_id': contract.hr_responsible_id.id,
                        'date_start': start_date,
                        'date_end': contract.date_end,
                        'notice_days': contract.notice_days,
                        'resource_calendar_id': contract.resource_calendar_id.id,
                        'work_entry_source': contract.work_entry_source,
                        'analytic_account_id': contract.analytic_account_id.id,
                        'notes': contract.notes,
                        'ministry_contract': contract.ministry_contract,
                        'time_credit': contract.time_credit
                    })
                    if contract.date_end and contract.date_start > date.today():
                        continue
                    else:
                        contract.sudo().write({'date_end': date.today().strftime(DEFAULT_SERVER_DATE_FORMAT)})
                    contract.sudo().write({'state': 'close'})
            # self.transfer_employee_id.sudo().write({'active': False})
            self.state = 'done'
            user_tz = self.env.user.tz or 'UTC'
            local_tz = timezone(user_tz)
            utc_now = fields.Datetime.now()
            local_time = utc_now.astimezone(local_tz)
            message = (
                f"Employee <b>{self.employee_id.name}</b> has been transferred "
                f"from <b>{prev_company}</b> To <b>{self.company_branch_id.name}</b> "
                f"on <b>{local_time.strftime('%Y-%m-%d %H:%M:%S')}</b>"
            )
            if self.responsible:
                message += f" Under the responsibility of <b>{self.responsible.name}</b>."
            self.message_post(body=message)
            new_emp.sponsorship_id = self.sponsorship_id.id
            if sponsorship != self.sponsorship_id:
                emp_message = _(
                    "<b>Sponsorship changed:</b> <br/>"
                    "<b>%s</b> → <b>%s</b>"
                ) % (sponsorship.name or 'None', self.sponsorship_id.name or 'None')

                self.employee_id.message_post(body=emp_message)
            if branch != self.branch_id:
                branch_message = _(
                    "<b>Branch changed:</b> <br/>"
                    "<b>%s</b> → <b>%s</b>"
                ) % (branch.name or 'None', self.branch_id.name or 'None')

                self.employee_id.message_post(body=branch_message)
        else:
            self.state = 'pending'

    def cancel_transfer(self):
        """ functionality of canceling transfer request"""
        for rec in self:
            rec.state = 'cancel'

    def request(self):
        res = super(EmployeeTransfer, self).request()
        for rec in self:
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(EmployeeTransfer, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.action_transfer()
        return res

    @api.onchange('employee_id')
    def onchange_employee_id(self):
        for rec in self:
            rec.sponsorship_id = rec.employee_id.sponsorship_id.id
            rec.branch_id = rec.employee_id.branch_id.id
            if not rec.transferred and rec.employee_id:
                rec.from_company_id = rec.employee_id.company_id.id

    def _cron_check_employee_transfer(self):
        today_transfer_employees = self.search([('state', '=', 'pending'), ('effective_date', '<=', date.today())])
        for emp in today_transfer_employees:
            emp.action_receive_employee()

    def reject(self):
        res = super(EmployeeTransfer, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res