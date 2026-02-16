import warnings
from email.policy import default

from odoo import models, fields, api, tools
from odoo.exceptions import ValidationError
import re
from odoo.osv import expression


class EmployeeInherit(models.Model):
    _inherit = 'hr.employee'

    personal_mobile = fields.Char(
        string='Mobile',
        related='address_home_id.mobile', store=True,
        help="Personal mobile number of the employee")
    joining_date = fields.Date(
        string='Joining Date',
        help="Employee joining date computed from the contract start date",
        compute='_compute_joining_date', store=True)
    id_expiry_date = fields.Date(
        string='Expiry Date',
        help='Expiry date of Identification ID')
    passport_expiry_date = fields.Date(
        string='Expiry Date',
        help='Expiry date of Passport ID')
    id_attachment_id = fields.Many2many(
        'ir.attachment', 'id_attachment_rel',
        'id_ref', 'attach_ref',
        string="Attachment",
        help='You can attach the copy of your Id')
    passport_attachment_id = fields.Many2many(
        'ir.attachment',
        'passport_attachment_rel',
        'passport_ref', 'attach_ref1',
        string="Attachment",
        help='You can attach the copy of Passport')
    employee_blood_group = fields.Selection(
        [('A+', 'A+ve'), ('B+', 'B+ve'), ('O+', 'O+ve'), ('AB+', 'AB+ve'),
         ('A-', 'A-ve'), ('B-', 'B-ve'), ('O-', 'O-ve'), ('AB-', 'AB-ve')],
        string='Blood Group')
    nominee = fields.Char(string="Nominee")
    nominee_contact = fields.Char(string="Nominee Contact Number")
    fam_ids = fields.One2many(
        'hr.employee.family', 'employee_id',
        string='Family', help='Family Information')
    trading_code = fields.Char(string='Trading Code')
    trading_code_id = fields.Many2one('trading.code', string="Trading Code")
    category_code_id = fields.Many2one('trading.category', string="MOL Trading Code")
    loan = fields.Boolean(default=False)
    prev_gratuity_date = fields.Date("Previous Gratuity Date")
    gratuity_settlement_ids = fields.One2many('hr.gratuity', 'employee_id')

    identification_id = fields.Char(string='Civil Id', groups="hr.group_hr_user", tracking=True)

    accommodation_state = fields.Selection([('bachelor', 'Bachelor'), ('sharing', 'Sharing'), ('family', 'Family')],
                                           string='Accommodation state')
    salary_payment_mode = fields.Selection([('bank', 'Bank'), ('transfer', 'Transfer'), ('cash', 'Cash')],
                                           string='Salary Payment Mode', required=True)
    employee_type = fields.Selection(selection_add=[('private', 'Private'), ('omani', 'Omani')],
                                     ondelete={'private': 'set default', 'omani': 'set default'}, tracking=True)
    employee_code = fields.Char(string="Employee Code", readonly=True)
    sponsorship_id = fields.Many2one('hr.employee.sponsorship', tracking=True, string='Sponsorship')
    nominee_rel = fields.Char(string="Nominee Relation")

    # @api.depends('contract_ids')
    # def _compute_job_position(self):
    #     for rec in self:
    #         running_contract = rec._origin.contract_ids.filtered(lambda x: x.state == 'open' and x.employee_id.id ==rec.id)
    #         if running_contract:
    #             rec.job_position_id = running_contract.job_id.id

    job_position_id = fields.Many2one('hr.job', string="Job position", readonly=False)
    social_sec_number = fields.Integer('Social Sec. Number')
    location_branch_id = fields.Many2one('res.branch', string='Location/Branch')
    from_location = fields.Many2one('travel.location', compute='compute_contract_location')
    eligible_sector = fields.Many2one('travel.location', compute='compute_contract_location', string='To Location')
    travel_allowance = fields.Float('Annual Travel Allowance')
    category = fields.Selection(
        [('officers', 'Officers & Others'), ('managers', 'Managers'), ('top_executive', 'Top Executives')],
        default='officers')
    business_allowance = fields.Float('Business Travel Allowance')
    facilities = fields.Selection(
        [('employee', 'All Managed by Employees'), ('accommodation_food', 'Company Provided Accommodation & Food'),
         ('accommodation_transport', 'Company Provided Accommodation & Transport'),
         ('accommodation', 'Company Provided Accommodation Only'),
         ('managed_by_client_allowance', 'Managed by Client Allowance provided based on the facilities')])
    deputed_organization = fields.Many2one('res.company', default=lambda self: self.env.company)
    is_omani = fields.Boolean(string="omani", compute="_compute_is_omani", copy=False)
    employement_status = fields.Selection([('bachlore', 'Bachlore'), ('family', 'Family')])
    visa_attachment_ids = fields.Many2many(
        'ir.attachment', 'visa_attachment_rel',
        'visa_id', 'attachment_id',
        string="Visa Attachments", help="Attach copies of your visa documents here")
    work_permit_expiry = fields.Date(string="Work Permit Expiry")
    work_permit_attachment_ids = fields.Many2many(
        'ir.attachment', 'work_permit_attachment_rel',
        'work_permit_id', 'attachment_id',
        string="Work Permit Attachments",
        help="Attach copies of your work permit documents here"
    )
    is_ot_required = fields.Boolean(default=False, string='OT Required')
    is_junior_staff = fields.Boolean(default=False, string='Junior Staff')
    ticket_type = fields.Selection([('air', 'Air'),
                                    ('air_bus', 'Air and Bus'),
                                    ('air_taxi', 'Air and Taxi'),
                                    ('bus', 'Bus'),
                                    ('company_car', 'Company Car'),
                                    ('rental_car', 'Rental Car')])

    def compute_contract_location(self):
        for rec in self:
            rec.from_location = False
            rec.eligible_sector = False
            contract_id = self.env['hr.contract'].search(
                [('employee_id', '=', rec.id), ('state', 'in', ['open', 'probation'])])
            for contract in contract_id:
                rec.from_location = contract.from_location.id
                rec.eligible_sector = contract.to_location.id

    @api.onchange('employee_type')
    def onchange_employee_type(self):
        self.employee_code = False

    def generate_code(self):
        for employee in self:
            if not employee.employee_code:
                if employee.employee_type == 'employee':
                    sequence_code = 'employee.sequence'
                elif employee.employee_type == 'private':
                    sequence_code = 'private.sequence'
                elif employee.employee_type == 'omani':
                    sequence_code = 'oman.sequence'
                else:
                    return
                # sequence_rec = self.env['ir.sequence'].search([('code', '=', sequence_code)], limit=1)
                # oman_pref = self.env['ir.sequence'].search([('code', '=', 'oman.sequence')])
                # prefix_val = sequence_rec.prefix
                # if not employee.employee_code:
                sequence = self.env['ir.sequence'].next_by_code(sequence_code)
                employee.employee_code = sequence
            else:
                raise ValidationError("Employee Code Already Generated For the Employee %s" % employee.display_name)

                # elif prefix_val not in employee.employee_code:
                #     sequence = self.env['ir.sequence'].next_by_code(sequence_code)
                #     employee.employee_code = sequence

    def _compute_employee_loans(self):
        """This compute the loan amount and total loans count of an employee.
            """
        self.loan_count = self.env['hr.loan'].search_count([('employee_id', '=', self.id)])

    # Loan Amount

    def _compute_loan_balance_amount(self):
        """This compute the loan total balance amount of an employee"""
        emp_loan = self.env['hr.loan'].search(
            [('employee_id', '=', self.id), ('state', '=', 'approve')])
        if emp_loan:
            self.loan = True
        amount = 0
        for loan in emp_loan:
            amount += loan.balance_amount
        if amount == 0:
            self.loan = False
        self.loan_balance_amount = amount

    loan_count = fields.Integer(string="Loan Count", compute='_compute_employee_loans')
    loan_balance_amount = fields.Integer(string='Loan Balance', compute='_compute_loan_balance_amount')

    def employee_loan_amount(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Request Loan',
            'view_mode': 'tree',
            'res_model': 'hr.loan',
            'domain': [('employee_id', '=', self.id)],
            'context': "{'create': False}"
        }

    @api.depends('contract_ids.state', 'contract_ids.date_start')
    def _compute_joining_date(self):
        for rec in self:
            contracts = rec._get_first_contracts()
            if contracts:
                rec.joining_date = min(contracts.mapped('date_start'))
            else:
                rec.joining_date = False

    # Employee Training
    employee_training_ids = fields.One2many('hr.employee.training', 'employee_id', string="Employee Training")

    @api.model
    def create(self, vals):
        employee = super(EmployeeInherit, self).create(vals)
        if 'job_id' in vals:
            job_position = self.env['visa.clearance.details'].search([('job_position_id', '=', vals['job_id'])],
                                                                     limit=1)
            if job_position:
                if job_position.number_of_clearance == 0:
                    raise ValidationError("No available visa clearances for this job position.")
                else:
                    job_position.number_of_clearance -= 1

        return employee

    @api.onchange('country_id')
    def _onchange_country(self):
        if self.country_id.code == 'OM':
            self.employee_type = 'omani'

    def name_get(self):
        result = []
        for rec in self:
            if rec.employee_code:
                result.append((rec.id, '[%s] %s' % (rec.employee_code, rec.name)))
            else:
                result.append((rec.id, '%s' % (rec.name)))
        return result

    @api.depends('country_id')
    def _compute_is_omani(self):
        for rec in self:
            rec.is_omani = rec.country_id.code == 'OM'

    @api.onchange('job_position_id')
    def onchange_job_position_id(self):
        for rec in self:
            if rec.job_position_id:
                rec.job_id = rec.job_position_id.id

    @api.onchange('job_id')
    def onchange_job_id(self):
        for rec in self:
            if rec.job_id:
                rec.job_position_id = rec.job_id.id

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = list(args or [])
        if name:
            args += ['|', ('name', operator, name), ('employee_code', operator, name)]
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)

    def _get_contracts(self, date_from, date_to, states=['open', 'probation'], kanban_state=False):
        """
        Overrides the default _get_contracts function to include the 'probation' state
        Returns the contracts of the employee between date_from and date_to
        """
        state_domain = [('state', 'in', states)]
        if kanban_state:
            state_domain = expression.AND([state_domain, [('kanban_state', 'in', kanban_state)]])

        return self.env['hr.contract'].search(
            expression.AND([[('employee_id', 'in', self.ids)],
                            state_domain,
                            [('date_start', '<=', date_to),
                             '|',
                             ('date_end', '=', False),
                             ('date_end', '>=', date_from)]]))


class HrEmployeeFamilyInfo(models.Model):
    """Table for keep employee family information"""

    _name = 'hr.employee.family'
    _description = 'HR Employee Family'

    employee_id = fields.Many2one('hr.employee', string="Employee",
                                  help='Select corresponding Employee',
                                  invisible=1)
    relation_id = fields.Many2one('hr.employee.relation', string="Relation",
                                  help="Relationship with the employee")
    member_name = fields.Char(string='Name')
    civil_id = fields.Char(string='Civil Id')
    passport_no = fields.Char(string='Passport No')
    member_contact = fields.Char(string='Contact No')
    birth_date = fields.Date(string="DOB", tracking=True)
    civil_id_expiry = fields.Date(string="Civil Id Expiry")
    passport_id_expiry = fields.Date(string="Passport ID Expiry")
    visa_number = fields.Char('Visa Number')
    visa_expiry = fields.Date(string="Visa Expiry")
    visa_attachment_ids = fields.Many2many(
        'ir.attachment',
        'member_info_visa_attachment_rel',  # Unique relation table
        'member_id',  # Column for this model's ID
        'attachment_id',  # Column for attachment IDs
        string="Visa Attachments",
        help="Attach visa documents."
    )
    passport_attachment_ids = fields.Many2many(
        'ir.attachment',
        'member_info_passport_attachment_rel',  # Unique relation table
        'member_id',  # Column for this model's ID
        'attachment_id',  # Column for attachment IDs
        string="Passport Attachments",
        help="Attach passport documents."
    )
    civil_id_attachment_ids = fields.Many2many(
        'ir.attachment',
        'member_info_civil_id_attachment_rel',  # Unique relation table
        'member_id',  # Column for this model's ID
        'attachment_id',  # Column for attachment IDs
        string="Civil ID Attachments",
    )


class EmployeeRelationInfo(models.Model):
    """Table for keep employee family information"""

    _name = 'hr.employee.relation'
    _description = 'Employee Relation'

    name = fields.Char(string="Relationship",
                       help="Relationship with thw employee")


class HrEmployeeBase(models.AbstractModel):
    _inherit = "hr.employee.base"

    def _inverse_work_contact_details(self):
        res = super(HrEmployeeBase, self)._inverse_work_contact_details()
        for employee in self:
            if employee.work_contact_id:
                employee.address_home_id = employee.work_contact_id.id
        return res


class ContractHistory(models.Model):
    _inherit = 'hr.contract.history'

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        # Reference contract is the one with the latest start_date.
        self.env.cr.execute("""CREATE or REPLACE VIEW %s AS (
            WITH contract_information AS (
                SELECT DISTINCT employee_id,
                                company_id,
                                FIRST_VALUE(id) OVER w_partition AS id,
                                MAX(CASE
                                    WHEN state='open' THEN 1
                                    WHEN state='draft' AND kanban_state='done' THEN 1
                                    ELSE 0 END) OVER w_partition AS is_under_contract
                FROM   hr_contract AS contract
                WHERE  contract.active = true
                WINDOW w_partition AS (
                    PARTITION BY contract.employee_id, contract.company_id
                    ORDER BY
                        CASE
                            WHEN contract.state = 'open' THEN 0
                            WHEN contract.state = 'draft' THEN 1
                            WHEN contract.state = 'close' THEN 2
                            WHEN contract.state = 'cancel' THEN 3
                            ELSE 4 END,
                        contract.date_start DESC
                    RANGE BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
                )
            )
            SELECT DISTINCT employee.id AS id,
                            employee.id AS employee_id,
                            employee.active AS active_employee,
                            contract.id AS contract_id,
                            contract_information.is_under_contract::bool AS is_under_contract,
                            employee.first_contract_date AS date_hired,
                            %s
            FROM       hr_contract AS contract
            INNER JOIN contract_information ON contract.id = contract_information.id
            RIGHT JOIN hr_employee AS employee
                ON  contract_information.employee_id = employee.id
                AND contract.company_id = employee.company_id
            WHERE   employee.employee_type IN ('employee', 'student', 'trainee', 'private', 'omani')
        )""" % (self._table, self._get_fields()))
