from odoo import fields, models

class LeaveTypeNameChange(models.Model):
    _inherit = 'hr.leave.type'

    allocation_validation_type= fields.Selection([
        ('no', 'No validation needed'),
        ('officer', 'Approved by Leave Officer'),
        ('set', "Set by Leave Officer")], default='officer', string='Approval')

    leave_validation_type = fields.Selection([
        ('no_validation', 'No Validation'),
        ('hr', 'By Leave Officer'),
        ('manager', "By Employee's Approver"),
        ('both', "By Employee's Approver and Leave Officer")], default='hr', string='Leave Validation')
