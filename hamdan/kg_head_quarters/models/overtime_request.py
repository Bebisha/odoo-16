from email.policy import default

from odoo import models, fields, api, _
from odoo.tools.populate import compute
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError, UserError


class OverTimeRequest(models.Model):
    _name = 'overtime.request'
    _description = 'Over Time Request'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'employee_id'

    # name = fields.Char(string="Name", default='New')
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True)
    date = fields.Date(default=fields.Date.today(), string="Date", required=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 tracking=True)
    hours_worked = fields.Float('Hours', required=True)
    ref = fields.Char(string="Reference", required=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    type = fields.Selection([('week_days', 'Week Days'), ('leave_days', 'Leave Days'), ('night', 'Night')],
                            string="OT Type", required=True)
    payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction', ondelete='cascade')
    amount = fields.Float(string="Amount", digits='Product Price')
    ot_batch_id = fields.Many2one('overtime.batch')
    company_id = fields.Many2one(comodel_name="res.company",related='ot_batch_id.company_id',string="Company")
    currency_id = fields.Many2one('res.currency', string="Currency", related="company_id.currency_id", readonly=True)
    ot_amount = fields.Monetary(string="Amount", currency_field="currency_id")


    # @api.depends('employee_id.contract_ids', 'hours_worked', 'type')
    # def _compute_amt(self):
    #     for rec in self:
    #         amount = 0
    #         if rec.type and rec.employee_id:
    #             # contract_ot_wage = rec.employee_id.contract_ids.filtered(lambda x: x.state == 'open')
    #             if rec.type == 'leave_days':
    #                 # amount = contract_ot_wage.ot_leave_day * rec.hours_worked
    #                 amount = rec.ot_batch_id.company_id.ot_leve_day_rate * rec.hours_worked
    #             elif rec.type == 'week_days':
    #                 amount = rec.ot_batch_id.company_id.ot_week_day_rate * rec.hours_worked
    #                 # contract_ot_wage = rec.employee_id.contract_ids.filtered(lambda x: x.state == 'open')
    #                 # amount = contract_ot_wage.ot_week_day * rec.hours_worked
    #             else:
    #                 amount = rec.ot_batch_id.company_id.ot_night_rate * rec.hours_worked
    #         rec.amount = amount

    #
    # @api.model_create_multi
    # def create(self, vals_list):
    #     """ assigning the sequence for the record """
    #     for vals in vals_list:
    #         vals['name'] = self.env['ir.sequence'].next_by_code('ot.req.seq')
    #     return super(OverTimeRequest, self).create(vals_list)

    def request(self):
        res = super(OverTimeRequest, self).request()
        for rec in self:
            running_contract = rec.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])[:1].id
            if not running_contract:
                raise ValidationError(_("The employee does not have a running/probation contract."))
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def reset_to_draft_ot(self):
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True

    def approve_ot(self):
        for rec in self:
            contract = rec.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])[:1]
            company = rec.ot_batch_id.company_id
            basic_salary = sum(
                contract.salary_rule_ids.filtered(lambda b: b.rule_type_id.category_id.code == 'BASIC').mapped(
                    'amount'))
            working_hours = contract.resource_calendar_id.hours_per_day
            if rec.type == 'leave_days':
                salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.ot_leave_day_salary_rule_id')
                ot_rate = company.ot_leve_day_rate
                if not salary_rule_id or salary_rule_id == '0':
                    raise ValidationError(_("Please configure a Salary Rule for OT Leave Days in the settings."))
            elif rec.type == 'week_days':
                salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.ot_week_salary_rule_id')
                ot_rate = company.ot_week_day_rate
                if not salary_rule_id or salary_rule_id == '0':
                    raise ValidationError(_("Please configure a Salary Rule for OT Week Days in the settings."))
            else:
                salary_rule_id = self.env['ir.config_parameter'].sudo().get_param(
                    'kg_head_quarters.ot_night_salary_rule_id')
                ot_rate = company.ot_night_rate
                if not salary_rule_id or salary_rule_id == '0':
                    raise ValidationError(_("Please configure a Salary Rule for OT Night in the settings."))
            per_day_salary = (basic_salary * 12) /365
            per_hour_salary = per_day_salary/working_hours
            amount = per_hour_salary * rec.hours_worked * ot_rate
            rec.ot_amount = amount
            vals = {
                'employee_id': rec.employee_id.id,
                'salary_rule_id': int(salary_rule_id),
                'amount': amount,
                'date': fields.date.today(),
                'effective_date': rec.effective_date,
                'notes': rec.ref,
                'state': 'approve',
                'ot_request_id': rec.id,
                'ref': self.ot_batch_id.name,
                'is_req_for_approval': False
            }
            payroll_transaction = self.env['payroll.transaction'].create(vals)

            self.payroll_transaction_id = payroll_transaction.id
            rec.state = 'approve'

    def cancel_ot(self):
        for rec in self:
            rec.state = 'cancel'
            rec.approval_state = False
            rec.is_req_for_approval = False
            rec.payroll_transaction_id.state = 'cancel'
