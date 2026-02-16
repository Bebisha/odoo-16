from odoo import fields, models, api, _
from datetime import timedelta, date
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class HrProbation(models.Model):
    _name = 'hr.probation'
    _description = 'Probation'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'employee_id'

    name = fields.Char(string="Reference", default="/", readonly=True, help="Name of the Probation")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    employee_ids = fields.Many2many('hr.employee', compute='_compute_employee_ids')
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Start Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string="Description")
    state = fields.Selection([
        ('ongoing', 'Probation'),
        ('done', 'Completed'),
        ('cancel', 'Cancelled'), ('reject', 'Rejected'),
    ], default='ongoing', string='Status', tracking=True, copy=False, readonly=False)
    end_date = fields.Date(string="End Date")
    probation_line_ids = fields.One2many('probation.line', 'probation_id', string="Probation Line")
    date = fields.Date(default=fields.Date.today())
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True)
    is_revised_salary = fields.Boolean('Is Revised', copy=False, default=False)
    revised_salary = fields.Monetary()
    currency_id = fields.Many2one(string="Currency", related='company_id.currency_id', readonly=True)
    contract_id = fields.Many2one('hr.contract')
    employee_code = fields.Char('Employee code',related='employee_id.employee_code',)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.probation.seq')
        return super(HrProbation, self).create(vals_list)

    @api.depends('date')
    def _compute_employee_ids(self):
        for rec in self:
            contracts = self.env['hr.contract'].search([('state', '=', 'probation')])
            rec.employee_ids = contracts.mapped('employee_id')

    def request(self):
        res = super(HrProbation, self).request()
        for rec in self:
            rec.is_req_for_approval = False
        return res

    # @api.depends('joining_date')
    # def _compute_end_date(self):
    #     """ Returns the end date after 3 months of joining"""
    #     self.end_date = False
    #     for rec in self:
    #         contract = rec.employee_id.contract_ids.filtered(lambda c: c.state == 'probation')[:1]
    #         probation_period = contract.probation_period
    #         if rec.joining_date:
    #             rec.end_date = rec.joining_date + relativedelta(days=int(probation_period))

    def approve(self):
        res = super(HrProbation, self).approve()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if not approval_vals.get('next_approval'):
            self.request_probation()
            self.approve_probation()
        return res

    def request_probation(self):
        """ Action for Requesting Probation"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.state = 'ongoing'

    def cancel_probation(self):
        """ Action for cancelling Probation"""
        for rec in self:
            rec.state = 'cancel'

    def approve_probation(self):
        """ Action for approving the Probation Request"""
        for rec in self:
            rec.contract_id.state = 'open'
            rec.state = 'done'
            # contract = rec.employee_id.contract_ids.filtered(lambda c:c.state == 'probation')
            # if len(contract) > 1:
            #     raise ValidationError(_("Employee have multiple contract on probation state."))
            # contract.state = 'close'
            # # contract = self.env['hr.contract'].search(
            # #     [('employee_id', '=', self.employee_id.id), ('state', '=', 'probation')])
            # if contract and self.is_revised_salary:
            #     new_contract = self.env['hr.contract'].create({
            #         'name': contract.name,
            #         'employee_id': contract.employee_id.id,
            #         'wage_type': contract.wage_type,
            #         # 'wage': self.revised_salary,
            #         'hr_responsible_id': contract.hr_responsible_id.id,
            #         'date_start': contract.date_start,
            #         'date_end': contract.date_end,
            #         'notice_days': contract.notice_days,
            #         'resource_calendar_id': contract.resource_calendar_id.id,
            #         'work_entry_source': contract.work_entry_source,
            #         'analytic_account_id': contract.analytic_account_id.id,
            #         'notes': contract.notes,
            #         'does_probation': contract.does_probation,
            #         'ministry_contract': contract.ministry_contract,
            #         'time_credit': contract.time_credit,
            #         'state': 'open'
            #     })
            #     rec.contract_id = new_contract.id
            #     rec.state = 'done'

            # rec.contract_id.state = 'open'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'ongoing'
            rec.approval_state = 'draft'
            req = rec.with_context(active_id=rec.id, active_model=rec._name)
            approval_vals = req.approval_id._get_initial_approval_structure()
            req._update_approval_state('request', approval_vals)
            self.contract_id.with_context(force_delete=True).unlink()
            contract = self.env['hr.contract'].search(
                [('employee_id', '=', self.employee_id.id)], order='id desc', limit=1)
            contract.state = 'probation'
            rec.is_req_for_approval = True
            rec.reset()

    def reject(self):
        res = super(HrProbation, self).reject()
        for rec in self:
            rec.state = 'reject'
            rec.contract_id.state = 'close'
        return res


class ProbationLine(models.Model):
    _name = 'probation.line'
    _description = 'Probation Line'

    date = fields.Date(string="Date", default=fields.Date.today())
    reviewer_id = fields.Many2one('res.users', string="Reviewer", required=True)
    review = fields.Char(string="Review", required=True)
    priority = fields.Selection([('0', 'Very Low'), ('1', 'Low'), ('2', 'Normal'), ('3', 'High')], string='Rating')
    probation_id = fields.Many2one('hr.probation', string="Probation")
    sequence = fields.Integer(default=10)
