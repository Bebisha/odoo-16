from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class EmployeeTraining(models.Model):
    _name = 'hr.employee.training'
    _description = 'Employee Training'
    _inherit = ['approval.mixin', 'mail.thread']
    _rec_name = 'employee_id'

    name = fields.Char(string="Name", default='New')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    start_date = fields.Date(string="Start Date", )
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    notes = fields.Html(string="Description")
    state = fields.Selection([
        ('draft', 'To start'),
        ('ongoing', 'Ongoing'),
        ('done', 'Completed'),
        ('hold', 'On Hold'),
        ('cancel', 'Cancelled'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    end_date = fields.Date(string="End Date", )
    training_course_id = fields.Many2one('course.course', string='Course', required=True)
    training_line_ids = fields.One2many('training.lines', 'training_id',
                                        string="Training line")
    training_type = fields.Selection([('internal', 'Internal Training'), ('external', 'External Training')],
                                     required=True, default='internal')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = "Training: " + self.env['hr.employee'].browse(
                vals['employee_id']).name + " /" + self.env['course.course'].browse(vals['training_course_id']).name
        return super(EmployeeTraining, self).create(vals_list)

    def request_training(self):
        """ Action for Requesting Training"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.state = 'ongoing'

    def cancel_training(self):
        """ Action for cancelling Training"""
        for rec in self:
            rec.state = 'cancel'

    def approve_training(self):
        """ Action for  complete Training"""
        for rec in self:
            rec.state = 'done'

    def hold_training(self):
        """ Action for  Hold Training"""
        for rec in self:
            rec.state = 'hold'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'


class TrainingCourse(models.Model):
    _name = 'course.course'
    _description = 'Course'

    name = fields.Char(string="Name")
    code = fields.Integer(string="Code")


class TrainingSubject(models.Model):
    _name = 'training.subject'
    _description = 'Subject'

    name = fields.Char(string="Name")
    code = fields.Integer(string="Code")
    course_id = fields.Many2one('course.course', string="Course")


class Traininglines(models.Model):
    _name = 'training.lines'
    _description = 'Training Lines'

    subject_id = fields.Many2one('training.subject', string="Subject", )
    start_date = fields.Date(string="Start Date", )
    end_date = fields.Date(string="End Date", )
    training_id = fields.Many2one('hr.employee.training')
    sequence = fields.Integer(default=10)
    course_id = fields.Many2one('course.course', compute='_compute_course_id')

    @api.depends('training_id.training_course_id')
    def _compute_course_id(self):
        self.course_id = False
        for rec in self:
            if rec.training_id.training_course_id:
                rec.course_id = rec.training_id.training_course_id.id
