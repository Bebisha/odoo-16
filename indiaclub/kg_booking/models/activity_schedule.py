from odoo import _, api, fields, models
from odoo.tools.misc import format_date

from odoo.exceptions import ValidationError, UserError
import datetime
from datetime import date, timedelta, time


class ActivitySchedule(models.Model):
    _name = 'activity.schedule'
    _description = 'Activity Schedule'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', copy=False,
                       readonly=True, index=True, default=lambda self: _('New'))
    activity_id = fields.Many2one('sports.activity')
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    date_from = fields.Date(string='Date From')
    date_to = fields.Date(string='Date To')
    slot_id = fields.Many2one('sports.slot', string='Slot')
    court_id = fields.Many2one('sports.court', string='Court')
    booking_date = fields.Datetime(string='Booking Date')
    membership_no = fields.Char('Membership No')
    gender = fields.Selection(
        [('male', 'Male'),
         ('female', 'Female'),
         ('others', 'Others'), ], string='Gender'
    )
    gsm = fields.Char(string='GSM')
    member_id = fields.Many2one('res.partner', string='Member')
    # member_id = fields.Many2one('member.registration', string='Member')
    state = fields.Selection([
        ('draft', 'Not Started'),
        ('ongoing', 'In Progress'),
        ('done', 'Completed'),
        ('cancel', 'Cancelled'),
    ], string="Status", required=True, tracking=True, default='draft')
    datetime_from = fields.Datetime(string='Datetieme(From)')
    datetime_to = fields.Datetime(string='Datetieme(To)')
    booking_id = fields.Many2one('member.approval')

    is_done = fields.Boolean(string='Is Done', default=False)
    is_schedule_act = fields.Boolean(string='Is Schedule Act', default=False)
    is_cancel = fields.Boolean(string='Is Cancel', default=False)
    status = fields.Char(compute='compute_state')

    @api.depends('booking_id')
    def compute_state(self):
        for record in self:
            record.status = str(record.booking_id.state)


    # def action_done(self):
    #     self.is_done = True
    #     self.booking_id.state = 'completed'
    #     self.write({'state': 'done'})

    def action_draft(self):
        self.is_schedule_act = False
        self.is_done = False
        self.is_cancel = False
        self.booking_id.state = 'approve'
        self.write({'state': 'draft'})

    def action_cancel(self):
        self.is_schedule_act = True
        self.is_done = True
        self.is_cancel = True
        self.write({'state': 'cancel'})

    def action_schedule_activity_new(self):
        self.is_schedule_act = True
        self.booking_id.state = 'completed'

        self.write({'state': 'done'})

    @api.model
    def create(self, vals):
        if vals['date_from'] > vals['date_to']:
            raise ValidationError(_('Start Date must be less than End Date'))
        vals['name'] = self.env['ir.sequence'].next_by_code('booking.schedules') or _('New')
        request = super(ActivitySchedule, self).create(vals)
        return request
