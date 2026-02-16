from odoo import models, fields, api
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class DepartmentClearance(models.Model):
    _name = 'department.clearance'
    _inherit = ['approval.mixin', 'mail.thread']
    _description = 'Department Clearance'
    _rec_name = 'department_id'

    # name = fields.Char(default='New')
    department_id = fields.Many2one('hr.department', string='Department', required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    # branch_id = fields.Many2one('res.branch', string='Branch')
    clearance_checklist_ids = fields.One2many('department.clearance.lines', 'department_clearance_id',
                                              string='Clearance Checklist', store=True)
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)
    dept_approval_user_ids = fields.Many2many('res.users', 'dept_approval_user_ids_rel', string="Permitted approvers")

    @api.model
    def default_get(self, fields_list):
        defaults = super(DepartmentClearance, self).default_get(fields_list)
        checklist_items = self.env['clearance.checklist'].search([], order="sequence asc")
        defaults['clearance_checklist_ids'] = [
            (0, 0, {'clearance_id': item.id, 'name': item.name, 'heading': item.heading,
                    'sequence': item.sequence, 'is_override': item.is_override, 'remarks': item.remarks})
            for item in checklist_items]
        return defaults

    # @api.model_create_multi
    # def create(self, vals_list):
    #     """ assigning the sequence for the record """
    #     for vals in vals_list:
    #         vals['name'] = self.env['ir.sequence'].next_by_code('department.clearance.seq')
    #     return super(DepartmentClearance, self).create(vals_list)

    def request(self):
        res = super(DepartmentClearance, self).request()
        for rec in self:
            rec.state = 'validate'
            rec.is_req_for_approval = False
        return res

    def approve(self):
        res = super(DepartmentClearance, self).approve()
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


class DepartmentClearanceLines(models.Model):
    _name = 'department.clearance.lines'
    _inherit = ['approval.mixin', 'mail.thread']
    _description = 'Department Clearance Lines'

    department_clearance_id = fields.Many2one('department.clearance')
    clearance_id = fields.Many2one('clearance.checklist')
    name = fields.Char(string='Name', required=True)
    heading = fields.Boolean(string='Heading')
    parent_id = fields.Many2one('clearance.checklist', string='Parent Checklist', domain=[('heading', '=', True)])
    sequence = fields.Integer(string='Sequence')
    remarks = fields.Char(string='Remarks')
    is_override = fields.Boolean(string='Override')
    display_type = fields.Selection([('line_section', 'Section')],
                                    string='Display Type', compute='_compute_display_type',store=True, readonly=True)

    @api.depends('heading')
    def _compute_display_type(self):
        for line in self:
            if line.heading:
                line.display_type = 'line_section'
            else:
                line.display_type = False

    def approve_check_list(self):
        print()
