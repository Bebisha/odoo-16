import datetime
from datetime import date
import pytz

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class KGTrainingRequestForm(models.Model):
    _name = 'kg.training.request.form'
    _description = 'Training Request Form'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Reference', copy=False,
                       readonly=True, index=True, default=lambda self: _('Draft'))
    first_name = fields.Char(string='First Name')
    last_name = fields.Char(string='Last Name')
    trainee_name = fields.Char(string='Trainee Name')
    course = fields.Many2one('kg.training.courses', string='Course')
    booking_date = fields.Date(string='Booking Date', default=str(date.today()))
    slot = fields.Many2one('kg.training.slots', string='Slots')
    fee_type = fields.Many2one('kg.training.fees', string='Fees')
    training_type = fields.Many2one('kg.training.type', string='Training Type')
    trainer_name = fields.Many2one('kg.trainer', string='Trainer')
    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.company.currency_id.id)
    total_fee = fields.Monetary(string='Total Amount')
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    start_datetime = fields.Datetime(string='Start DateTime')
    to_datetime = fields.Datetime(string='End DateTime')

    state = fields.Selection(
        selection=[('draft', 'Draft'), ('approve', 'Approved'), ('cancel', 'Cancelled'), ('reject', 'Rejected')],
        string='Status', required=True, readonly=True, copy=False, tracking=True, default='draft')
    is_approve = fields.Boolean(default=False, string='Is Approve')
    is_reject = fields.Boolean(default=False, string='Is Reject')
    is_cancel = fields.Boolean(default=False, string='Is Cancel')

    @api.constrains('start_date','end_date')
    def _constrains_date(self):
        for rec in self:
            if rec.start_date and rec.end_date:
                if rec.start_date > rec.end_date:
                    raise ValidationError(_('Start Date must be less than End Date'))

    @api.model
    def create(self, vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('kg.training.request.form')
        res = super(KGTrainingRequestForm, self).create(vals)
        a = str(res.first_name) + ' ' + str(res.last_name)
        res.trainee_name = a
        return res

    @api.onchange('fee_type')
    def _onchange_type_amount(self):
        for rec in self:
            if rec.fee_type:
                rec.training_type = rec.fee_type.type
                rec.total_fee = rec.fee_type.amount

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = self.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)
        return tz.localize(datetime.datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    def combine_slot_time(self, dt, slot):
        slot_time = datetime.timedelta(hours=float(slot))
        slot_hrs_time = datetime.datetime.strptime(str(slot_time), '%H:%M:%S')
        slot_hr_to_time = slot_hrs_time.time()
        hour_datetime = datetime.datetime.combine(dt, slot_hr_to_time)
        date_time = datetime.datetime.strptime(str(hour_datetime), "%Y-%m-%d %H:%M:%S")
        slot_date_from = self.tz_datetime(date_time.year, date_time.month, date_time.day,
                                          date_time.hour, date_time.minute)
        return slot_date_from

    @api.onchange('slot', 'start_date','end_date')
    def onchange_slot_datetime(self):
        for rec in self:
            if rec.slot and rec.start_date and rec.end_date:
                slot1_date_from = rec.combine_slot_time(rec.start_date, rec.slot.from_time)
                slot2_date_to = rec.combine_slot_time(rec.end_date, rec.slot.to_time)
                rec.start_datetime = slot1_date_from
                rec.to_datetime = slot2_date_to

    def kg_action_approve(self):
        self.is_approve = True
        self.is_reject = True
        self.write({'state': 'approve'})

    def kg_action_reject(self):
        self.is_reject = True
        self.is_approve = True
        self.is_cancel = True
        self.write({'state': 'reject'})

    def kg_action_cancel(self):
        self.is_cancel = True
        self.is_approve = True
        self.is_reject = True
        self.write({'state': 'cancel'})

    def training_action_draft(self):
        self.is_cancel = False
        self.is_approve = False
        self.is_reject = False
        self.write({'state': 'draft'})
