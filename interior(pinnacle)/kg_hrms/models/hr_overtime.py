import datetime

# from datetime import datetime

from odoo import fields, models, api
from odoo.exceptions import UserError
from odoo.tools.safe_eval import pytz


class HROvertime(models.Model):
    _name = 'hr.overtime.attendance'
    _description = 'HR Overtime'
    _inherit = ['mail.thread']

    name = fields.Char("Description", copy=False, tracking=True)
    employee_code = fields.Char("Staff ID", copy=False, tracking=True, related='employee_id.employee_code',store=True)
    employee_id = fields.Many2one('hr.employee', string="Staff Name", copy=False, tracking=True)
    user_id = fields.Many2one('res.users', related='employee_id.user_id')
    department_id = fields.Many2one('hr.department', string="Department", copy=False, tracking=True,
                                    related='employee_id.department_id')
    designation = fields.Char('Designation', copy=False, tracking=True, related='employee_id.designation')
    project_id = fields.Many2one('project.project', string="Project", copy=False, tracking=True,store=False)
    project = fields.Char(string="Project")
    vehicle = fields.Char("Vehicle Detail", copy=False, tracking=True)
    normal_ot = fields.Float("Normal OT", copy=False, tracking=True)
    holiday_ot = fields.Float("Holiday OT", copy=False, tracking=True)
    overtime_type = fields.Selection([('normal', 'Normal'), ('holiday', 'Holiday')])
    working_hours = fields.Float("Total Working Hours", copy=False, tracking=True, compute='get_total_hours')
    daily_hour = fields.Float("Daily Hour", copy=False, tracking=True)
    ot_hour = fields.Float("OT Hour", copy=False, tracking=True)
    date = fields.Date(default=fields.date.today())
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approve', 'Approved')],
        default='draft')
    remark = fields.Char(string='Remark')

    @api.depends('daily_hour', 'ot_hour')
    def get_total_hours(self):
        for rec in self:
            rec.working_hours = rec.ot_hour + rec.daily_hour

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = self.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)
        return tz.localize(datetime.datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    def calculate_overtime(self):
        for i in self:
            if i.employee_id:
                resource_id = i.employee_id.resource_calendar_id
                if i.date:
                    week = i.date.weekday()
                    if any(resource_id.attendance_ids.filtered(
                            lambda x: x.dayofweek == str(week) and x.day_period == 'afternoon')):
                        # if str(week) == k.dayofweek and k.day_period == 'afternoon':
                        k = resource_id.attendance_ids.filtered(
                            lambda x: x.dayofweek == str(week) and x.day_period == 'afternoon')
                        work_to = k.hour_to
                        work_hour = str(datetime.timedelta(hours=work_to))
                        date_time_obj = str(i.date) + ' ' + work_hour
                        date_time_work_from = datetime.datetime.strptime(date_time_obj, '%Y-%m-%d %H:%M:%S')
                        work_to = date_time_work_from + datetime.timedelta(hours=i.ot_hour)
                        from_date = self.tz_datetime(date_time_work_from.year, date_time_work_from.month,
                                                     date_time_work_from.day,
                                                     date_time_work_from.hour, date_time_work_from.minute)
                        to_date = self.tz_datetime(work_to.year, work_to.month,
                                                   work_to.day,
                                                   work_to.hour, work_to.minute)
                        overtime = self.env['hr.overtime'].create({'employee_id': i.employee_id.id,
                                                                   'duration_type': 'hours',
                                                                   'date_from': from_date,
                                                                   'date_to': to_date,
                                                                   'type': 'leave',
                                                                   'project_id': i.project_id.id})
                        i.state = 'approve'
                        overtime.approve()
                    else:
                        raise UserError("Please Add a day period for overtime day: Afternoon")
                else:
                    raise UserError("Please add date for calculating overtime request")
            else:
                raise UserError("Kindly add a Employee")
