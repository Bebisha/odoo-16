from odoo import models, fields, api
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class SalaryCertificate(models.Model):
    _name = 'salary.certificate'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='Salary Certificate:')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    date = fields.Date(string="Application Date", default=fields.Date.today())
    company_id = fields.Many2one('res.company', string='Company',
                                 related='employee_id.company_id',
                                 help="Company")
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    end_date = fields.Date(string="Last Working Date")
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    bank_id = fields.Many2one('res.bank', string="Bank")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('salary.certificate.sequence')
        return super(SalaryCertificate, self).create(vals_list)

    def request(self):
        res = super(SalaryCertificate, self).request()
        for rec in self:
            rec.state = 'validate'
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(SalaryCertificate, self).approve()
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

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        for rec in self:
            contract = rec.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])[:1]
            rec.end_date = contract.date_end if contract else False
            
    def get_manager(self):
        """It Return the employee manager from res.config.settings to the salary certificate report template"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        emp_manager_id = int(get_param('kg_head_quarters.employee_manager_id'))
        manager_obj = self.env['hr.employee'].browse(emp_manager_id)
        return manager_obj
