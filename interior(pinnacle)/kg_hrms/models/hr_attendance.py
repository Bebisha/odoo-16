from odoo import api, fields, models, _


class Attendance(models.Model):
    _inherit = "hr.attendance"

    project = fields.Char()
    date = fields.Date()
    designation = fields.Char(related='employee_id.designation', store=True)
    supervisor = fields.Char('PM/Site Engineer')
    employee_code = fields.Char(string='Staff ID', related='employee_id.employee_code', store=True)
    remark = fields.Char(string='Remark')