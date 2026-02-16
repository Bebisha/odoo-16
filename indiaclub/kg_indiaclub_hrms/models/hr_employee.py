from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class KGhremployee(models.Model):
    _inherit = "hr.employee"

    passport_date = fields.Date(string='Passport Date',tracking=True)
    passport_expiry_date = fields.Date(string='Passport Expiry Date',tracking=True)
    labour_card_number = fields.Char(string="Labour Card Number",tracking=True)
    labour_card_expiry_date = fields.Date(string="Labour Card Expiry Date",tracking=True)
    occupational_health_card_number = fields.Char(string="Occupational Health Card Number",tracking=True)
    occupational_health_card_expiry_date = fields.Date(string="Occupational Health Card Expiry Date",tracking=True)
    medical_insurance_number = fields.Char(string="Medical Insurance Number",tracking=True)
    kg_date_of_joining = fields.Date(string="Date of Joining",tracking=True)
    employee_sequence = fields.Char(string="Employee Code", copy=False, readonly=True, index=True,
                                    default=lambda self: _('New'),tracking=True)
    emirates_id = fields.Char(string='Emirates ID',tracking=True)
    emirates_issue_date = fields.Date(string='Emirates ID Issue Date',tracking=True)
    emirates_expiry_date = fields.Date(string='Emirates ID Expiry Date',tracking=True)
    personal_no = fields.Char('Personal NO.',tracking=True)
    address_home_id = fields.Many2one(
        'res.partner', 'Address',
        help='Enter here the private address of the employee, not the one linked to your company.',
        groups="hr.group_hr_user", tracking=True,
        domain="[('type', 'in', ['contact', 'private', 'other']), '|', ('company_id', '=', False), ('company_id', '=', company_id)]"
    )

    @api.constrains('emirates_issue_date', 'emirates_expiry_date')
    def _check_emirates_dates(self):
        today = date.today()
        for record in self:
            if record.emirates_issue_date and record.emirates_expiry_date:
                if record.emirates_expiry_date < record.emirates_issue_date:
                    raise ValidationError("Emirates ID Expiry Date cannot be before Emirates ID Issue Date.")
                if record.emirates_issue_date > today:
                    raise ValidationError("Emirates ID Issue Date cannot be in the future.")
                if record.emirates_expiry_date < today:
                    raise ValidationError("Emirates ID Expiry Date cannot be in the past.")

    @api.model
    def create(self, vals):
        if vals.get('employee_sequence', _('New')) == _('New'):
            vals['employee_sequence'] = self.env['ir.sequence'].next_by_code(
                'kg.employee.sequence') or _('New')
        return super(KGhremployee, self).create(vals)


class ResBank(models.Model):
    """inherited to add field"""
    _inherit = 'res.bank'

    routing_code = fields.Char(string="Routing Code", size=9, required=True,
                               help="Bank Route Code")


class KGhremployeePublic(models.Model):
    _inherit = "hr.employee.public"

    passport_date = fields.Date(string='Passport Date')
    passport_expiry_date = fields.Date(string='Passport Expiry Date')
    labour_card_number = fields.Char(string="Labour Card Number")
    labour_card_expiry_date = fields.Date(string="Labour Card Expiry Date")
    occupational_health_card_number = fields.Char(string="Occupational Health Card Number")
    occupational_health_card_expiry_date = fields.Date(string="Occupational Health Card Expiry Date")
    medical_insurance_number = fields.Char(string="Medical Insurance Number")
    kg_date_of_joining = fields.Date(string="Date of Joining")
    employee_sequence = fields.Char(string="Employee Code", copy=False, readonly=True, index=True,
                                    default=lambda self: _('New'))
    emirates_id = fields.Char(string='Emirates ID')
    emirates_issue_date = fields.Date(string='Emirates ID Issue Date')
    emirates_expiry_date = fields.Date(string='Emirates ID Expiry Date')
    personal_no = fields.Char('Personal NO.')

    e_c1_name = fields.Char(string='Emergency Contact')
    e_c1_relationship = fields.Char(string='Relationship')
    e_c1_street = fields.Char(string='Street')
    e_c1_street2 = fields.Char(string='Street2')
    e_c1_city = fields.Char(string='City')
    e_c1_state_id = fields.Many2one('res.country.state', string='State')
    e_c1_country_id = fields.Many2one('res.country', string='Country')
    e_c1_ph1 = fields.Char(string='Phone1')
    e_c1_ph2 = fields.Char(string='Phone2')

    e_c2_name = fields.Char(string='Emergency Contact')
    e_c2_relationship = fields.Char(string='Relationship')
    e_c2_street = fields.Char(string='Street')
    e_c2_street2 = fields.Char(string='Street2')
    e_c2_city = fields.Char(string='City')
    e_c2_state_id = fields.Many2one('res.country.state', string='State')
    e_c2_country_id = fields.Many2one('res.country', string='Country')
    e_c2_ph1 = fields.Char(string='Phone1')
    e_c2_ph2 = fields.Char(string='Phone2')

    mc_dr_name = fields.Char(string='Doctor')
    mc_street = fields.Char(string='Street')
    mc_street2 = fields.Char(string='Street2')
    mc_city = fields.Char(string='City')
    mc_state_id = fields.Many2one('res.country.state', string='State')
    mc_country_id = fields.Many2one('res.country', string='Country')
    mc_ph1 = fields.Char(string='Phone1')
    mc_ph2 = fields.Char(string='Phone2')
    mc_blogroup = fields.Char(string='Blood Group')
    mc_medical_conditions = fields.Char(string='Medical Conditions')
    mc_allergies = fields.Char(string='Allergies')
    mc_medications = fields.Char(string='Current Medications')
    dependents_line = fields.One2many('hr.employee.dependents.line', 'employee_id', string='Dependents Lines')
    leave_history_line = fields.One2many('hr.leave', 'employee_id', string='History Lines')
    education_line = fields.One2many('hr.employee.education.line', 'employee_id', string='Education Lines')
    launguage_line = fields.One2many('hr.employee.launguage.line', 'employee_id', string='Launguage Lines')
    facilitates_line = fields.One2many('hr.employee.facilitates.line', 'employee_id', string='Facilitates Lines')
    job_role_line = fields.One2many('hr.job.line', 'employee_id', string='Job History', copy=False)
    transportation_id = fields.Many2one('employee.transportation', string='Transportation', )
    pickup_point = fields.Char(string='Pickup Point', )
    land_mark = fields.Char(string='Land Mark', )
    accomadtion_id = fields.Many2one('employee.accomadation', string='Accommodation', )
    telephone_id = fields.Many2one('employee.telephone', string='Telephone', )
    room_no = fields.Char(string='Room No')
    beneficiary_line = fields.One2many('hr.employee.beneficiary.line', 'employee_id', string='Beneficiary Lines')
    fam_ids = fields.One2many('hr.employee.family', 'employee_id', string='Family', help='Family Information')
    project_manager_id = fields.Many2one('hr.employee', string='R2 Approver')
    children = fields.Integer(string='Number of Children', compute='_count_children', store=True)
    passport_expiry = fields.Date('Passport Expiry Date')
    passport_country = fields.Many2one('res.country', string='Country of Passport')
    insurance_no = fields.Integer(string='Insurance Number')
    insurance_cmp = fields.Char(string='Insurance Company')
    insurance_expiry = fields.Date('Insurance Expiry Date')
    eid_no = fields.Char(string='Emirates ID Number')
    eid_expiry = fields.Date('Emirates ID Expiry Date')
    # image_emp_show = fields.Image("Image", max_width=1920, max_height=1920)
    citizenship = fields.Many2one('res.country', string='Citizenship')
    joining_date = fields.Date(string='Joining Date', help="Employee joining date ")
    leaving_date = fields.Date(string='Leaving Date', help="Employee Leaving date ")
    user_type = fields.Selection([('report_user', 'Report User'), ('attendance_user', 'Attendance User')],
                                 'Mobile User Type')
    state = fields.Selection([
        ('active', 'ACTIVE'),
        ('in_progress', 'In PROGRESS'),
        ('medical_pending', 'Medical Pending'),
        ('non_active', 'NON-ACTIVE'),
        ('on_leave', 'ON LEAVE')
    ], string='Status', default='active', tracking=True, copy=False, readonly=False,
    )
    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True)
    emp_type = fields.Selection([('in_house', 'In house'), ('hired', 'Hired')], 'Employee Type')
    active_state = fields.Selection([('active', 'Active'), ('inactive', 'Inactive')], 'Active/Inactive')
    uname = fields.Char('User Name')
    password = fields.Char('Password')
    schedule_id = fields.Many2one('schedule.details', string='Schedule Details', required=True)

class HrEmployeeBaseKg(models.AbstractModel):
    _inherit = "hr.employee.base"

    department_id = fields.Many2one('hr.department', 'Department', domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",tracking=True)
    member_of_department = fields.Boolean("Member of department", compute='_compute_part_of_department',
                                          search='_search_part_of_department',
                                          help="Whether the employee is a member of the active user's department or one of it's child department.",tracking=True)
    job_id = fields.Many2one('hr.job', 'Job Position',
                             domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",tracking=True)
    job_title = fields.Char("Job Title", compute="_compute_job_title", store=True, readonly=False,tracking=True)
    company_id = fields.Many2one('res.company', 'Company',tracking=True)
    address_id = fields.Many2one('res.partner', 'Work Address', compute="_compute_address_id", store=True,
                                 readonly=False,
                                 domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",tracking=True)
    work_phone = fields.Char('Work Phone', compute="_compute_phones", store=True, readonly=False,tracking=True)
    mobile_phone = fields.Char('Work Mobile', compute="_compute_work_contact_details", store=True,
                               inverse='_inverse_work_contact_details',tracking=True)
    work_email = fields.Char('Work Email', compute="_compute_work_contact_details", store=True,
                             inverse='_inverse_work_contact_details',tracking=True)
    work_contact_id = fields.Many2one('res.partner', 'Work Contact', copy=False,tracking=True)
    related_contact_ids = fields.Many2many('res.partner', 'Related Contacts', compute='_compute_related_contacts',tracking=True)
    related_contacts_count = fields.Integer('Number of related contacts', compute='_compute_related_contacts_count',tracking=True)
    work_location_id = fields.Many2one('hr.work.location', 'Work Location', compute="_compute_work_location_id",
                                       store=True, readonly=False,
                                        tracking = True,
                                       domain="[('address_id', '=', address_id), '|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    user_id = fields.Many2one('res.users',tracking=True)
    resource_id = fields.Many2one('resource.resource',tracking=True)
    resource_calendar_id = fields.Many2one('resource.calendar',
                                           domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",tracking=True)
    parent_id = fields.Many2one('hr.employee', 'Manager', compute="_compute_parent_id", store=True, readonly=False,
                                domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",tracking=True)
    coach_id = fields.Many2one(
        'hr.employee', 'Coach', compute='_compute_coach', store=True, readonly=False,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        help='Select the "Employee" who is the coach of this employee.\n'
             'The "Coach" has no specific rights or responsibilities by default.',tracking=True)
    tz = fields.Selection(
        string='Timezone', related='resource_id.tz', readonly=False,
        help="This field is used in order to define in which timezone the resources will work.",tracking=True)
    hr_presence_state = fields.Selection([
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('to_define', 'To Define')], compute='_compute_presence_state', default='to_define',tracking=True)
    last_activity = fields.Date(compute="_compute_last_activity")
    last_activity_time = fields.Char(compute="_compute_last_activity",tracking=True)
    # hr_icon_display = fields.Selection([
    #     ('presence_present', 'Present'),
    #     ('presence_absent_active', 'Present but not active'),
    #     ('presence_absent', 'Absent'),
    #     ('presence_to_define', 'To define'),
    #     ('presence_undetermined', 'Undetermined')], compute='_compute_presence_icon',tracking=True)
    show_hr_icon_display = fields.Boolean(compute='_compute_presence_icon',tracking=True)
    # employee_type = fields.Selection([
    #     ('employee', 'Employee'),
    #     ('student', 'Student'),
    #     ('trainee', 'Trainee'),
    #     ('contractor', 'Contractor'),
    #     ('freelance', 'Freelancer'),
    # ], string='Employee Type', default='employee', required=True,
    #     tracking=True,
    #     help="The employee type. Although the primary purpose may seem to categorize employees, this field has also an impact in the Contract History. Only Employee type is supposed to be under contract and will have a Contract History.")

