from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class HrClearance(models.Model):
    _name = 'hr.clearance'
    _description = 'Employee Clearance'
    _inherit = 'mail.thread'
    _rec_name = 'name'

    name = fields.Char(string='Code', copy=False, help="Code")
    employee_id = fields.Many2one('hr.employee', string='Employee')
    employee_ids = fields.Many2many('hr.employee', compute='_compute_employee_ids')
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    reason = fields.Text(string='Reason of Resignation')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    expected_revealing_date = fields.Date(string='Expected Last Day of Employee', related='employee_id.resign_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string="Description")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Department Approved'),
        ('approve_it', 'IT Dept Approved'),
        ('approve_finance', 'Finance Dept Approved'),
        ('approve_property', 'Property Dept Approved'),
        ('approve_purchase', 'Purchase Dept Approved'),
        ('approve_hr', 'HR Dept Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)

    # It Department Clearance
    laptop = fields.Boolean(string="Laptop Returned", default=False)
    subscription = fields.Boolean(string='List of subscriptions sent to your office e-mail', default=False)
    approve_it_dept = fields.Boolean(string="Approval IT Dept", default=False)
    it_user = fields.Many2one("res.users", store=True, compute='get_users')
    # Finance Department
    entitlement = fields.Boolean(string='Entitlement', default=False)
    loan_due = fields.Boolean(string="Loan Clearance", default=False)
    salary_adv_due = fields.Boolean(string="Salary Advance Clearance", default=False)
    balance_leave = fields.Boolean(string='Balances Leave (where applicable)')
    approve_acc_dept = fields.Boolean(string="Approval Finanace Dept", default=False)
    payroll_user = fields.Many2one("res.users", store=True, compute='get_users')
    # Property Dept
    access_card = fields.Boolean(string='Access Cards', default=False)
    medical_card = fields.Boolean(string='Medical Cards', default=False)
    sim_card = fields.Boolean(string='Sim Cards / Phone', default=False)
    keys = fields.Boolean(string='Keys', default=False)
    approve_property_dept = fields.Boolean(string="Approval Payroll Dept", default=False)
    property_user = fields.Many2one("res.users", store=True, compute='get_users')
    # Hr Dept
    approve_hr_dept = fields.Boolean(string="Approval HR Dept", default=False)
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')

    # Purchase
    purchase_settlement = fields.Boolean(string="Purchase Settlement", default=False)
    approve_purchase_dept = fields.Boolean(string="Approval Purchase Dept", default=False)
    purchase_user = fields.Many2one("res.users", store=True, compute='get_users')

    clearance_date = fields.Date(string="Clearance Date", default=fields.Date.context_today, )
    clearance_officer = fields.Many2one('res.users', string="Clearance Officer")
    # Own Department Clearance
    files_documents = fields.Boolean(string='Files and Documents', default=False)
    stationary = fields.Boolean(string='Keys/ Manuals / Books / Stationery Items', default=False)
    assignment = fields.Boolean(string='Assignment details, worksheets, remaining files', default=False)
    location = fields.Boolean(string='Location of all folder(s), and all file name', default=False)
    approve_dept = fields.Boolean(string="Approve Department", default=False)
    division_user = fields.Many2one("res.users", store=True, compute='get_users')
    employee_asset_ids = fields.One2many('hr.employee.assets', 'employee_asset_id')

    @api.onchange('employee_id')
    def onchange_employee_asset(self):
        for empl_asset in self.env['hr.employee.assets'].search([('employee_id', '=', self.employee_id.id)]):
            self.write({
                'employee_asset_ids': [(4, empl_asset.id)],
            })
        for empl_asset_damage in self.env['hr.assets.damage'].search([('employee_id', '=', self.employee_id.id)]):
            self.write({
                'employee_asset_ids': [(4, empl_asset_damage.id)],
            })

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.employee.assets')
        return super(HrClearance, self).create(vals_list)

    @api.depends('clearance_date')
    def _compute_employee_ids(self):
        for rec in self:
            resignation = self.env['hr.resignation'].search([('state', '=', ('confirm', 'approved'))])
            rec.employee_ids = resignation.mapped('employee_id')

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            if rec.employee_manager_id:
                rec.division_user = rec.employee_manager_id and rec.employee_manager_id.user_id and rec.employee_manager_id.user_id.id or False
            rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            rec.it_user = int(get_param('kg_head_quarters.it_user'))
            rec.purchase_user = int(get_param('kg_head_quarters.purchase_user'))
            rec.payroll_user = int(get_param('kg_head_quarters.payroll_user'))
            rec.property_user = int(get_param('kg_head_quarters.property_user'))

    def request_clearance(self):
        """ Action for Requesting clearance"""
        for rec in self:
            rec.state = 'request'

    def cancel_clearance(self):
        """ Action for cancelling clearance"""
        for rec in self:
            rec.state = 'cancel'

    def approve_clearance(self):
        """ Action for approving the clearance Request of Respectve Department"""
        for rec in self:
            if rec.division_user.id == self.env.user.id:
                if rec.files_documents == False:
                    raise ValidationError(_('Please fill in all details....'))
                elif rec.stationary == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.assignment == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.location == False:
                    raise ValidationError('Please fill in all details....')
                else:
                    rec.state = 'validate'
                    rec.approve_dept = True
            else:
                raise ValidationError('Only User assigned for Current Division can approve...')
            # rec.state = 'validate'

    def approve_it_clearance(self):
        """ Action for Approving Clearnace from IT Dept"""
        for rec in self:
            if rec.it_user.id == self.env.user.id:
                if rec.laptop == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.subscription == False:
                    raise ValidationError('Please fill in all details....')
                else:
                    rec.state = 'approve_it'
                    rec.approve_it_dept = True
            else:
                raise ValidationError('Only User assigned for Information Technology Department can approve...')

    def approve_finance_clearance(self):
        """ Action for Approving Clearance from Finance Dept"""
        for rec in self:
            if rec.payroll_user.id == self.env.user.id:
                if rec.entitlement == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.loan_due == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.salary_adv_due == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.balance_leave == False:
                    raise ValidationError('Please fill in all details....')
                else:
                    rec.state = 'approve_finance'
                    rec.approve_acc_dept = True
            else:
                raise ValidationError('Only User assigned for Payroll – Human Resouces can approve...')

    def approve_property_clearance(self):
        """ Action for Approving clearance from Property Dept"""
        for rec in self:
            if rec.property_user.id == self.env.user.id:
                if rec.access_card == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.medical_card == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.sim_card == False:
                    raise ValidationError('Please fill in all details....')
                elif rec.keys == False:
                    raise ValidationError('Please fill in all details....')
                else:
                    rec.state = 'approve_property'
                    rec.approve_property_dept = True

            else:
                raise ValidationError('Only User assigned for Property can approve...')

    def approve_purchase_clearance(self):
        """ Action for Approving Purchase Clearance"""
        for rec in self:
            if rec.purchase_user.id == self.env.user.id:
                if rec.purchase_settlement == False:
                    raise ValidationError('Please fill in all details....')
                else:
                    rec.state = 'approve_purchase'
                    rec.approve_purchase_dept = True
            else:
                raise ValidationError('Only User assigned for Purchase can approve...')

    def approve_hr_clearance(self):
        """ Action for Approving clearance from HR Department"""
        for rec in self:
            res_obj = self.env['hr.resignation'].search([('employee_id', '=', self.employee_id.id)])
            if rec.hr_user.id == self.env.user.id:
                if res_obj.state in ('confirm', 'approved'):
                    rec.state = 'approve_hr'
                    for asset in self.employee_asset_ids:
                        asset.return_assets()
                else:
                    raise ValidationError(_('Please Confirm your Resignation'))
            else:
                raise ValidationError(_('Only User assigned for HR can approve...'))

    def reject_clearance(self):
        """ Action for rejecting request"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
