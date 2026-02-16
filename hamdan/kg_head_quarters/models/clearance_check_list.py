from odoo import models, fields


class ClearanceChecklist(models.Model):
    _name = 'clearance.checklist'
    _description = 'Clearance Checklist'
    _order = 'sequence'
    _inherit = ['mail.thread']

    name = fields.Char(string='Name', required=True)
    heading = fields.Boolean(string='Heading')
    parent_id = fields.Many2one('clearance.checklist', string='Parent Checklist', domain=[('heading', '=', True)])
    sequence = fields.Integer(string='Sequence')
    employee_clearance_id = fields.Many2one('employee.clearance')
    department_clearance_id = fields.Many2one('department.clearance')
    remarks = fields.Char(string='Remarks')
    is_override = fields.Boolean(string='Override')


