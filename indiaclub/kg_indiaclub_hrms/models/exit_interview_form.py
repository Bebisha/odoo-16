from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ExitInterviewForm(models.Model):
    _name = 'exit.interview.form'
    _description = 'Exit Interview Form'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Reference', copy=False,
                       readonly=True, index=True, default=lambda self: _('Draft'))
    employee_id = fields.Many2one('hr.employee', string='Employee')
    contract_id = fields.Many2one('hr.contract', string='Contract')
    manager_id = fields.Many2one('hr.employee', string='Manager')
    requestor_id = fields.Many2one('res.users', string='Requestor', default=lambda self: self.env.user)
    department_id = fields.Many2one('hr.department', string="Department")
    position_id = fields.Many2one('hr.job', string='Job Position')
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    request_date = fields.Date(string='Request Date', default=str(date.today()))
    last_working_date = fields.Date(string='Last Day of Work')
    exit_type = fields.Selection([('other', 'Other'), ('resign', 'Resignation'), ('terminate', 'Termination')],
                                 string="Exit Type", default="other")
    state = fields.Selection([('draft', 'Draft'),
                              ('waiting', 'Waiting'),
                              ('approved', 'Approved'),
                              ('confirmed', 'Confirmed'),
                              ('reject', 'Reject'),
                              ('cancel', 'Cancel')], string="State", default="draft")
    reason_for_exit = fields.Text(string="Reason For Exit")

    is_submit = fields.Boolean(default=False)
    is_approve = fields.Boolean(default=False)
    is_confirm = fields.Boolean(default=False)
    is_reject = fields.Boolean(default=False)
    is_cancel = fields.Boolean(default=False)

    @api.onchange('employee_id')
    def _onchange_employee(self):
        for rec in self:
            if rec.employee_id:
                rec.contract_id = rec.employee_id.contract_id
                rec.department_id = rec.employee_id.department_id
                rec.manager_id = rec.employee_id.parent_id
                rec.position_id = rec.employee_id.job_id

    @api.constrains('last_working_date')
    def _constrains_date(self):
        for rec in self:
            if rec.last_working_date < date.today():
                raise UserError(_('Last Working Date Must Be Greater Than Today Date'))

    @api.constrains('employee_id')
    def employee_constrains(self):
        for rec in self:
            record_id = self.env['exit.interview.form'].search(
                [('employee_id', '=', rec.employee_id.id), ('state', '=', 'confirmed')])
            length_record = len(record_id)
            if length_record != 0:
                raise UserError(_("Sorry You Have Already Applied Exit Interview Form"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('kg.exit.interview.form')
        return super(ExitInterviewForm, self).create(vals_list)

    def action_submit(self):
        self.is_submit = True
        self.write({'state': 'waiting'})

    def action_approve(self):
        self.is_approve = True
        self.write({'state': 'approved'})

    def action_confirm(self):
        self.is_confirm = True
        self.write({'state': 'confirmed'})

    def action_reject(self):
        self.is_reject = True
        self.write({'state': 'reject'})

    def action_cancel(self):
        self.is_cancel = True
        self.is_submit = True
        self.is_approve = True
        self.is_confirm = True
        self.is_reject = True
        self.write({'state': 'cancel'})

    def action_set_draft(self):
        self.is_cancel = False
        self.is_submit = False
        self.is_approve = False
        self.is_confirm = False
        self.is_reject = False
        self.write({'state': 'draft'})

    def interview_exit_cron(self):
        cron_id = self.env['exit.interview.form'].search(
            [('state', '=', 'confirmed'), ('last_working_date', '<', date.today())])
        for rec in cron_id:
            employee_id = rec.employee_id
            employee_id.write({'active': False})

