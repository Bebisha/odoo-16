from odoo import _, api, fields, models
from odoo.tools.misc import format_date

from odoo.exceptions import ValidationError, UserError
import datetime
from datetime import date, timedelta, time
import re


class SportsSlot(models.Model):
    _name = 'sports.slot'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'slot'

    name = fields.Char(string='Name', copy=False, readonly=True, index=True, default=lambda self: _('New'))
    slot_1 = fields.Char(string='Slot', store=True, compute='get_slot', default='', required=True)
    slot = fields.Char(string='Slot', compute='compute_slot', store=True, default='', required=True)
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    time_from = fields.Char(string='Time From')
    time_to = fields.Char(string='Time To')
    from_time = fields.Float(string='Start Time')
    to_time = fields.Float(string='End Time')
    sports_id = fields.Many2one('sports.activity', string='Select Sports', required=True)
    court_id = fields.Many2many('sports.court', string='Select Court', required=True)
    remarks = fields.Text(string='Remarks')
    from_time_ampm = fields.Char(string='from', readonly="True")
    to_time_ampm = fields.Char(string='To', readonly="True")
    session = fields.Char(string='Session')
    sport_rel_id = fields.Many2one('sports.activity', string="Sports Related")
    sequence = fields.Char(string="Sequence", default="New", readonly=True, required=True)
    handle_seq = fields.Char(string="Handle Seq")
    active = fields.Boolean(default=True)
    block_sunday = fields.Boolean(string="Block for Sunday")
    cleaning_block = fields.Boolean(string="Block for Cleaning Except for Sunday")

    @api.onchange('sports_id')
    def onchange_sports(self):
        for rec in self:
            rec.court_id = False
            courts = rec.sports_id.court_ids
            if courts:
                rec.court_id = [(4, court.id) for court in courts]
            return {'domain': {'court_id': [('id', 'in', rec.sports_id.court_ids.ids)]}}

    @api.onchange('from_time', 'to_time')
    def onchange_time(self):
        if self.from_time:
            for record in self:
                if record.from_time < 0 or record.from_time > 23.99:
                    raise ValidationError("Start Time should be between 0 and 23.99")

        if self.to_time:
            for record in self:
                if record.to_time < 0 or record.to_time > 23.99:
                    raise ValidationError("End Time should be between 0 and 23.99")

    @api.onchange('to_time')
    def onchange_totime(self):
        if self.to_time:
            for record in self:
                if record.from_time >= record.to_time:
                    raise ValidationError("End Time must be greater than Start Time")
                    # record.to_time = False

    @api.constrains('slot')
    def _constrains_name(self):
        for rec in self:
            if rec.slot:
                slot_id = self.env['sports.slot'].search(
                    [('sports_id', '=', rec.sports_id.id), ('from_time', '=', rec.from_time),
                     ('to_time', '=', rec.to_time)])
                if len(slot_id) > 1:
                    raise UserError(_('This Slot already exists!'))

    @api.onchange('from_time')
    def changefromtime_am_pm(self):
        for record in self:
            value = record.from_time
            if value:
                hour = int(value)
                minute = round((value - hour) * 60)
                am_pm = "AM" if hour < 12 else "PM"
                if hour == 0:
                    hour = 12
                elif hour > 12:
                    hour -= 12
                record.from_time_ampm = "%d:%02d %s" % (hour, minute, am_pm)
            else:
                record.from_time_ampm = False

    @api.onchange('to_time')
    def changetotime_am_pm(self):
        for record in self:
            value = record.to_time
            if value:
                hour = int(value)
                minute = round((value - hour) * 60)
                am_pm = "AM" if hour < 12 else "PM"
                if hour == 0:
                    hour = 12
                elif hour > 12:
                    hour -= 12
                record.to_time_ampm = "%d:%02d %s" % (hour, minute, am_pm)
            else:
                record.to_time_ampm = False

    @api.depends('from_time', 'to_time')
    def get_slot(self):
        for rec in self:
            if rec.from_time and rec.to_time:
                s1 = str('{0:02.0f}:{1:02.0f}'.format(*divmod(rec.from_time * 60, 60)))
                s2 = str('{0:02.0f}:{1:02.0f}'.format(*divmod(rec.to_time * 60, 60)))
                rec.slot_1 = s1 + '-' + s2
            # if self.from_time_ampm and self.to_time_ampm:
            #     t1 = self.from_time_ampm
            #     t2 = self.to_time_ampm
            #     self.slot = t1 + '-' + t2

    @api.depends('from_time', 'to_time')
    def compute_slot(self):
        for rec in self:
            if rec.from_time and rec.to_time:
                if rec.from_time_ampm and rec.to_time_ampm:
                    t1 = rec.from_time_ampm
                    t2 = rec.to_time_ampm
                    rec.slot = t1 + '-' + t2

            # s1= str(self.time_from)
            # s2= str(self.time_to)
            # t1 = timedelta(hours=self.from_time)
            # t2 = timedelta(hours=self.to_time)
            # t11 = datetime.datetime.strptime(str(t1),'%H:%M:%S')
            # t22 = datetime.datetime.strptime(str(t2),'%H:%M:%S')
            # t11 = "{:%H:%M}".format(t1)
            # t22 = "{:%H:%M}".format(t2)

    @api.model
    def create(self, vals):
        vals['sequence'] = self.env['ir.sequence'].next_by_code('sports.court.seq') or _('New')
        request = super(SportsSlot, self).create(vals)
        return request
