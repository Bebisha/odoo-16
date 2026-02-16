from odoo import models, fields, api


class KGHRLeave(models.Model):
    _inherit = "hr.leave"

    remaining_leave = fields.Integer(string="Remaining Leave", compute="compute_leave")
    last_leave_id = fields.Many2one('hr.leave', compute="compute_leave")

    @api.depends('holiday_status_id', 'number_of_days_display')
    def compute_leave(self):
        for rec in self:
            if rec.holiday_status_id or rec.number_of_days_display:
                hr_leave_id = self.search(
                    [('employee_id', '=', rec.employee_id.id), ('holiday_status_id', '=', rec.holiday_status_id.id),
                     ('state', '=', 'validate')])
                get_leave = sum(hr_leave_id.mapped('number_of_days_display'))

                last_leave = hr_leave_id[1]
                rec.last_leave_id = last_leave.id

                allocation_id = self.env['hr.leave.allocation'].search(
                    [('employee_id', '=', rec.employee_id.id), ('holiday_status_id', '=', rec.holiday_status_id.id)],
                    limit=1)
                allocate_leave = allocation_id.number_of_days_display
                rec.remaining_leave = allocate_leave - get_leave
            else:
                rec.remaining_leave = 0
                rec.last_leave_id = False
