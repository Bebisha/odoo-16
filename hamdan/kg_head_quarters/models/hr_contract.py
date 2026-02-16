# -*- coding: utf-8 -*-


from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.populate import compute
from dateutil.relativedelta import relativedelta
from odoo.osv import expression
from datetime import timedelta




class HrContractInherit(models.Model):
    _name = 'hr.contract'
    _inherit = ['hr.contract', 'approval.mixin']

    ministry_contract = fields.Char(string="Ministry Contract", required=True)
    ministry_attachment_id = fields.Many2many(
        'ir.attachment',
        'ministry_attachment_rel',
        'ministry_ref', 'attach_ref3',
        string="Ministry Attachment",
        help='You can attach the Ministry Contract', required=True)
    # Employee Transfer
    emp_transfer = fields.Many2one('employee.transfer', string='Transferred Employee', help="Transferred employee")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    does_probation = fields.Boolean(string="Does Probation", compute="_compute_does_probation", default=False)
    salary_rule_ids = fields.One2many('kg.hr.salary.rule', 'contract_id',
                                      store=True,
                                      readonly=False, ondelete='cascade',
                                      help="computation for rule in payslip .Update the rule_id.code  in this formula"
                                           "result = (sum(value.amount for value in contract.salary_rule_ids if value.rule_type_id.code==rule_id.code)/payslip.current_month_days)*payslip.duration",
                                      )
    alw_ded_rule = fields.Many2many('hr.salary.rule', compute='_compute_salary_rule_ids')
    business_allowance = fields.Float('Family Travel Allowance')
    travel_allowance = fields.Float('Annual Travel Allowance')
    probation_period = fields.Integer('Probation period Days')

    @api.depends('employee_id', 'probation_period')
    def _compute_does_probation(self):
        """this Boolean field become True when Employee have more than One contract and have probation period"""
        for rec in self:
            rec.does_probation = False
            if rec.employee_id:
                rec.does_probation = rec.probation_period > 1 and not len(self.employee_id.contract_ids) > 1

    travel_medium = fields.Many2one('travel.medium', string='Travel Medium')
    from_location = fields.Many2one("travel.location", string='From location')
    to_location = fields.Many2one("travel.location", string='To location')
    overtime_pay = fields.Monetary('Overtime Pay')
    # housing_allowance = fields.Monetary(string="Housing Allowance", required=True)
    # transportation_allowance = fields.Monetary(string="Transportation Allowance", required=True)
    # other_allowance = fields.Monetary(string="Other Allowance", required=True)
    is_probation = fields.Boolean(copy=False)
    is_omani = fields.Boolean(string="omani", related='employee_id.is_omani', copy=False)
    wage = fields.Monetary('Wage', required=True, tracking=True, help="Employee's monthly gross wage.",
                           compute='_compute_wage')
    ot_week_day = fields.Monetary(string="Over Time Week Days")
    ot_leave_day = fields.Monetary(string="Over Time Leave Days")
    bus_ticket_eligibility = fields.Float('Bus Ticket Eligibility', readonly=False)
    air_ticket_eligibility = fields.Float('Air Ticket Eligibility', readonly=False)

    @api.model_create_multi
    def create(self, vals_list):
        """ Returns the state of employee transfer """
        res = super(HrContractInherit, self).create(vals_list)
        for vals in vals_list:
            if res.emp_transfer:
                res.emp_transfer.write(
                    {'state': 'done'})
            if res.employee_id and not res.employee_id.employee_code:
                res.employee_id.generate_code()
        return res

    @api.onchange('state')
    def onchange_state(self):
        """ Check if the contract is approved or not"""
        if self.state != 'draft' and self.is_done == False:
            raise UserError(_("Please get the Contract Approved before Proceeding"))
        # if self.state == 'probation':
        #     if not self.is_probation:
        #         self.env['hr.probation'].create({
        #             'employee_id': self.employee_id.id,
        #
        #         })
        #     else:
        #         raise ValidationError(_('Probation has already created for this employee'))

    # Employee Probation
    state = fields.Selection(
        selection=[('draft', 'New'), ('probation', 'Probation'), ('open', 'Running'), ('close', 'Expired'),
                   ('cancel', 'Cancelled')])

    def _get_default_notice_days(self):
        """ Default functionality of fetching notice period for resignation"""
        if self.env['ir.config_parameter'].get_param(
                'kg_head_quarters.notice_period'):
            return self.env['ir.config_parameter'].get_param(
                'kg_head_quarters.no_of_days')
        else:
            return 0

    # Resignation Module
    notice_days = fields.Integer(string="Notice Period", default=_get_default_notice_days)

    # gratuity Allowance
    gratuity_allowance = fields.Float(string="Gratuity Allowance")

    def probation(self):
        # if not self.employee_id.employee_code:
        #     return {
        #         'name': 'Generate Employee Code?',
        #         'type': 'ir.actions.act_window',
        #         'res_model': 'employee.code.wizard',
        #         'view_mode': 'form',
        #         'target': 'new',
        #         'context': {'default_employee_id': self.employee_id.id},
        #     }
        if self.probation_period <= 0:
            raise ValidationError("Probation period must be greater than zero.")
        self.state = 'probation'
        if not self.is_probation:
            self.env['hr.probation'].create({
                'employee_id': self.employee_id.id,
                'contract_id': self.id,
                'end_date': self.date_start + relativedelta(days=int(self.probation_period))

            })
            self.is_probation = True

        else:
            raise ValidationError(_('Probation has already created for this employee'))

    @api.depends('employee_id')
    def _compute_employee_contract(self):
        for contract in self.filtered('employee_id'):
            contract.job_id = contract.employee_id.job_id
            contract.department_id = contract.employee_id.department_id
            contract.resource_calendar_id = contract.employee_id.resource_calendar_id
            contract.company_id = contract.employee_id.company_id

    @api.depends('structure_type_id')
    def _compute_salary_rule_ids(self):
        for rec in self:
            rec.alw_ded_rule = rec.structure_type_id.default_struct_id.rule_ids.filtered(
                    lambda x: x.category_id.code in ['BASIC', 'ALW']).ids


    @api.depends('salary_rule_ids')
    def _compute_wage(self):
        for rec in self:
            rec.wage = sum(
                rec.salary_rule_ids.filtered(lambda x: x.rule_type_id.category_id.code in ['BASIC', 'ALW']).mapped(
                    'amount'))

    @api.constrains('employee_id', 'state', 'kanban_state', 'date_start', 'date_end')
    def _check_current_contract(self):

        """
        Overriding existing _check_current_contract to add state probation,
         Two contracts in state [incoming | open | close] cannot overlap """
        for contract in self.filtered(lambda c: (c.state not in ['draft', 'cancel'] or c.state == 'draft' and c.kanban_state == 'done') and c.employee_id):
            domain = [
                ('id', '!=', contract.id),
                ('employee_id', '=', contract.employee_id.id),
                ('company_id', '=', contract.company_id.id),
                '|',
                    ('state', 'in', ['open','probation', 'close']),
                    '&',
                        ('state', '=', 'draft'),
                        ('kanban_state', '=', 'done') # replaces incoming
            ]

            if not contract.date_end:
                start_domain = []
                end_domain = ['|', ('date_end', '>=', contract.date_start), ('date_end', '=', False)]
            else:
                start_domain = [('date_start', '<=', contract.date_end)]
                end_domain = ['|', ('date_end', '>', contract.date_start), ('date_end', '=', False)]

            domain = expression.AND([domain, start_domain, end_domain])
            if self.search_count(domain):
                raise ValidationError(
                    _(
                        'An employee can only have one contract at the same time. (Excluding Draft and Cancelled contracts).\n\nEmployee: %(employee_name)s',
                        employee_name=contract.employee_id.name
                    )
                )

    def _cron_check_probation_end(self):
        today = fields.Date.today()
        contracts = self.search([
            ('state', '=', 'probation'),
            ('probation_period', '>', 0)
        ])
        for contract in contracts:
            probation_end_date = contract.date_start + timedelta(days=contract.probation_period)
            if today <= probation_end_date <= today + timedelta(days=7):
                employee = contract.employee_id
                department_head = employee.department_id.manager_id
                if department_head:
                    self.env['mail.activity'].create({
                        'res_model_id': self.env['ir.model']._get_id('hr.employee'),
                        'res_id': employee.id,
                        'user_id': department_head.user_id.id,
                        'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                        'summary': 'Probation Period Ending Soon',
                        'note': f'The probation period for {employee.name} will end on {probation_end_date}. Please take the necessary action.',
                        'date_deadline': probation_end_date,
                    })


class KGHRSalaryRule(models.Model):
    _name = "kg.hr.salary.rule"

    contract_id = fields.Many2one('hr.contract')
    rule_type_id = fields.Many2one('hr.salary.rule',
                                   )
    alw_ded_ids = fields.Many2many(related='contract_id.alw_ded_rule')
    currency_id = fields.Many2one(related='contract_id.currency_id')
    amount = fields.Monetary()


# class EmployeeCodeWizard(models.TransientModel):
#     _name = 'employee.code.wizard'
#     _description = 'Employee Code Confirmation Wizard'
#
#     employee_id = fields.Many2one('hr.employee', string="Employee", required=True)
#
#     def action_generate_code(self):
#         """Generate employee code if confirmed."""
#         if self.employee_id:
#             self.employee_id.generate_code()
#         return {'type': 'ir.actions.act_window_close'}