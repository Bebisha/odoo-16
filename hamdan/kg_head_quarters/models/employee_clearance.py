from email.policy import default

from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import RedirectWarning, UserError, ValidationError


class EmployeeClearance(models.Model):
    _name = 'employee.clearance'
    _inherit = ['approval.mixin', 'mail.thread']
    _description = 'Employee Clearance'

    name = fields.Char(default='New')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    job_id = fields.Many2one('hr.job', string='Designation', related='employee_id.job_id')
    emp_code = fields.Char(string='Employee Code', related='employee_id.employee_code')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    department_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    branch_id = fields.Many2one('res.branch', string='Branch')
    date_of_joining = fields.Date(string='Date of Joining', related='employee_id.joining_date')
    date_of_resignation = fields.Date(string='Date of Resignation')
    last_working_date = fields.Date(string='Last Working Date')
    clearance_check_list_ids = fields.One2many('employee.clearance.lines', 'emp_clearance_id',
                                               string='Clearance Checklist',
                                               compute='_compute_clearance_check_list_ids',
                                               store=True, readonly=False)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    emp_resignation_id = fields.Many2one('hr.resignation', 'Resignation')
    allowed_approval_user_ids = fields.Many2many('res.users', string="Permitted approvers",
                                                 compute='_compute_clearance_check_list_ids')
    approval_line_ids = fields.One2many('emp.clearance.approval.lines', 'emp_clearance_id',
                                        string='Clearance Checklist',
                                        compute='_compute_clearance_check_list_ids',
                                        store=True, readonly=False)
    emp_settlement_id =fields.Many2one('hr.gratuity', string="Employee Settlement")
    emp_settlement_count = fields.Integer(compute='_compute_emp_settlement_count')


    def _compute_emp_settlement_count(self):
        for rec in self:
            if rec.employee_id:
                rec.emp_settlement_count = self.env['hr.gratuity'].sudo().search_count(
                    [('employee_id', '=', rec.employee_id.id),('state', '!=', 'cancel')])
            else:
                rec.emp_settlement_count = 0


    @api.depends('department_id')
    def _compute_clearance_check_list_ids(self):
        for rec in self:
            rec.clearance_check_list_ids = [(5, 0, 0)]
            checklist_items = self.env['department.clearance'].search(
                [('department_id', '=', rec.department_id.id), ('company_id', '=', rec.company_id.id),
                 ('state', '=', 'approve')],
                limit=1)
            rec.allowed_approval_user_ids = checklist_items.mapped(
                'dept_approval_user_ids') if checklist_items else False
            rec.clearance_check_list_ids = [
                (0, 0, {'clearance_id': item.clearance_id.id, 'name': item.name, 'heading': item.heading,
                        'sequence': item.sequence, 'is_override': item.is_override, 'remarks': item.remarks})
                for item in checklist_items.clearance_checklist_ids] if checklist_items else False
            if not rec.approval_line_ids:
                rec.approval_line_ids = [(5, 0, 0)]
                checklist_items_head = rec.clearance_check_list_ids.filtered(lambda x: x.heading == True)
                rec.approval_line_ids = [
                    (0, 0, {'name': item.name, 'clearance_lines_id': item._origin.id,
                            'sequence': item.sequence})
                    for item in checklist_items_head] if checklist_items_head else False

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('emp.clearance.seq')
        return super(EmployeeClearance, self).create(vals_list)

    def request(self):
        res = super(EmployeeClearance, self).request()
        for rec in self:
            if any(line.state == 'not_approved' for line in rec.approval_line_ids):
                raise UserError("Cannot proceed with the request. All approval lines must be approved.")
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(EmployeeClearance, self).approve()
        for rec in self:
            next_approval = rec.approvals_json.get('next_approval', False)
            if not next_approval:
                rec.state = 'approve'
        return res

    def cancel(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False

    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
            rec.reset()

    def employee_settlement(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.gratuity',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_employee_id': self.employee_id.id,
                'default_emp_clearance_id': self.id,
                'default_grat_date':  self.last_working_date,
                'default_emp_clearance_id_readonly': True,

            }
        }

    def employee_settlement_smart_button(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Employee Settlement',
            'view_mode': 'tree,form',
            'res_model': 'hr.gratuity',
            'domain': [('employee_id', '=', self.employee_id.id),('state', '!=', 'cancel')],
            'res_id': self.id,
            'context': "{'create': False}"
        }


class EmployeeClearanceLines(models.Model):
    _name = 'employee.clearance.lines'
    _inherit = ['approval.mixin', 'mail.thread']
    _description = 'Employee Clearance Lines'

    emp_clearance_id = fields.Many2one('employee.clearance')
    clearance_id = fields.Many2one('clearance.checklist')
    name = fields.Char(string='Name', required=True)
    heading = fields.Boolean(string='Heading')
    parent_id = fields.Many2one('clearance.checklist', string='Parent Checklist', domain=[('heading', '=', True)])
    sequence = fields.Integer(string='Sequence')
    remarks = fields.Char(string='Remarks')
    is_override = fields.Boolean(string='Override')
    recovery_status = fields.Selection([('yes', 'Yes'), ('no', 'No'), ('due', 'Due Date')], default='no')
    recovery_if_any = fields.Monetary("Recovery if Any")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, required=True)
    display_type = fields.Selection([('line_section', 'Section')],
                                    string='Display Type', compute='_compute_display_type', store=True, readonly=True)

    @api.depends('heading')
    def _compute_display_type(self):
        for line in self:
            if line.heading:
                line.display_type = 'line_section'
            else:
                line.display_type = False


class EmpClearanceApprovalLines(models.Model):
    _name = 'emp.clearance.approval.lines'

    name = fields.Char(string='Name', required=True)
    emp_clearance_id = fields.Many2one('employee.clearance')
    clearance_lines_id = fields.Many2one('employee.clearance.lines')
    approved_user_id = fields.Many2one('res.users', store=True, string="Approved User")
    sequence = fields.Integer(string='Sequence')
    state = fields.Selection([('approved', 'Approved'), ('not_approved', 'Not Approved')], string="State",
                             default='not_approved')

    def approve_check_list(self):
        for line in self:
            # line.approved_user_id = self.env.user.id
            if self.env.user.id not in line.emp_clearance_id.allowed_approval_user_ids.ids:
                raise ValidationError(_("%s is not allowed to approve.") % self.env.user.name)
            line.write({'approved_user_id': self.env.user.id, 'state': 'approved'})
