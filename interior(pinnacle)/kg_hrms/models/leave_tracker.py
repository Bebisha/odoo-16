from odoo import api, fields, models, tools, _
from odoo.osv import expression


class LeaveReport(models.Model):
    _inherit = "hr.leave.report"

    doj = fields.Date(string="DOJ",related='employee_id.first_contract_date')
    emp_id = fields.Char(string="ID No",related='employee_id.employee_code')
    designation = fields.Char(string="Designation",related='employee_id.designation')
    from_vacation = fields.Date(string="From Vacation",related='employee_id.last_vacation')

    @api.model
    def action_time_off_tracking(self):
        domain = [('holiday_type', '=', 'employee')]

        if self.env.context.get('active_ids'):
            domain = expression.AND([
                domain,
                [('employee_id', 'in', self.env.context.get('active_ids', []))]
            ])

        return {
            'name': _('Time Off Tracking'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.leave.report',
            'view_mode': 'tree,pivot,form',
            'search_view_id': [self.env.ref('hr_holidays.view_hr_holidays_filter_report').id],
            'domain': domain,
            'context': {
                'search_default_group_type': True,
                'search_default_year': True,
                'search_default_validated': True,
                'search_default_active_employee': True,
                'search_default_group_employee': True,
            }
        }


class LeaveTracker(models.TransientModel):
    _name = "leave.tracker"

    si_no = fields.Integer(string="SINO")
    employee_id = fields.Many2one('hr.employee',string="Name")
    emp_id = fields.Char(string="ID No")
    doj = fields.Date(string="DOJ")
    designation = fields.Char(string="Designation")
    from_vacation = fields.Date(string="From Vacation")
    leave_due_amt = fields.Float()
    status = fields.Char(string="Leave Status")

    def load_tracker_wise_tree(self):
        emp_ids =  self.env['hr.employee'].search([])
        track_rec = self.env['leave.tracker'].search([])
        for el in track_rec:
            el.unlink()
        view_list = []
        si_no = 1
        for line in emp_ids:
            view_id = self.env['leave.tracker'].create(
                {'si_no': si_no,
                 'emp_id': line.employee_code, 'employee_id':line.id,
                 'doj': line.first_contract_date, 'designation': line.designation, 'from_vacation': line.last_vacation, 'status': '',
                 'leave_due_amt': line.leave_due})
            view_list.append(view_id.id)
            si_no += 1
        return {
            'name': _('Leave Due Tracker'),
            'view_type': 'form',
            'view_mode': 'tree,pivot',
            # 'pivot_view_id': [self.env.ref('kg_hrms.view_tracker_pivot').id],
            # 'view_id': self.env.ref('kg_hrms.view_tracker_tree').id,
            # 'context':{'search_default_group_by_boe_id': 1},
            'res_model': 'leave.tracker',
            'type': 'ir.actions.act_window',
            'target': 'main'
        }



