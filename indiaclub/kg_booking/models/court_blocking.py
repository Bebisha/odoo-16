from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Datetime
from datetime import datetime, date, timedelta, time


class CourtBlocking(models.Model):
    _name = 'court.blocking'
    _description = 'Court Blocking'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Reason")
    from_date = fields.Date('From Date')
    to_date = fields.Date('To Date')
    sports_ids = fields.Many2many('sports.activity', 'sports_court_block_rel', string='Sports')
    court_ids = fields.Many2many('sports.court', 'court_blocking_rel', string="Court")
    slot_ids = fields.Many2many('sports.slot', 'slot_ids_rel', string="Slot",
                                domain="[('court_id', 'in', court_ids),('sports_id', 'in', sports_ids)]")
    handle_seq = fields.Char()
    state = fields.Selection([
        ('draft', 'Open'),
        ('in_progress', 'In Progress'),
        ('done', 'Completed'),
        ('cancel', 'Cancelled'),
    ], string="Status", required=True, tracking=True, default='draft')
    selected_dates = fields.Selection(selection='_get_selected_dates', string='Selected Dates')
    block_line_ids = fields.One2many('court.block.lines', 'block_id', string="Block Lines")
    is_multiple_date = fields.Boolean('Multiple Boolean', default=False)

    @api.onchange('is_multiple_date')
    def onchange_is_multiple_date(self):
        if self.is_multiple_date:
            self.from_date = False
            self.to_date = False
        else:
            self.block_line_ids = False

    @api.onchange('from_date', 'to_date')
    def onchange_dates(self):
        # if self.from_date:
        #     for rec in self:
        #         if rec.from_date < date.today():
        #             raise ValidationError(_('The "From date" should be a date in the future or the present.'))
        if self.to_date:
            for rec in self:
                if rec.to_date < date.today():
                    raise ValidationError(_('The "To date" should be a date in the future or the present.'))
                if rec.to_date and rec.from_date:
                    if rec.from_date > rec.to_date:
                        raise ValidationError(_('The "End date" should be set to a date that comes after the start date.'))


    @api.depends('from_date', 'to_date')
    def _get_selected_dates(self):
        date_list = []
        if self.from_date and self.to_date:
            current_date = self.from_date
            while current_date <= self.to_date:
                date_list.append((current_date, current_date.strftime('%Y-%m-%d')))
                current_date += timedelta(days=1)

        return date_list

    @api.onchange('sports_ids')
    def onchange_sports(self):
        for rec in self:
            rec.court_ids = False
            courts = rec.sports_ids.court_ids
            if courts:
                rec.court_ids = [(4, court.id) for court in courts]
            return {'domain': {'court_ids': [('id', 'in', rec.sports_ids.court_ids.ids)]}}

    def action_assign(self):
        data = self.env['member.approval'].search(
            [('date_from', '>=', self.from_date), ('date_from', '<=', self.to_date), ('state', '!=', 'cancel'),
             ('court_id', 'in', self.court_ids.ids), ('sports_activity', 'in', self.sports_ids.ids),('slot_id','in',self.slot_ids.ids)])
        if data:
            raise UserError(
                'There are already some bookings for the game courts. Do cancel all manually and try again')
        for line in self.block_line_ids:
            line_data = self.env['member.approval'].search(
            [('date_from', '>=', line.start_date), ('date_from', '<=', line.end_date), ('state', '!=', 'cancel'),
             ('court_id', 'in', self.court_ids.ids), ('sports_activity', 'in', self.sports_ids.ids),('slot_id','in',self.slot_ids.ids)])
            if line_data:
                raise UserError(
                    'There are already some bookings for the game courts. Do cancel all manually and try again!!!!!')

        if self.state == 'draft':
            self.state = 'in_progress'

    def action_done(self):
        if self.state == 'in_progress':
            self.state = 'done'

    def action_cancel(self):
        self.state = 'cancel'

    @api.model
    def create(self, vals):
        data = self.env['member.approval'].search(
            [('date_from', '>=', vals['from_date']), ('date_from', '<=', vals['to_date']), ('state', '!=', 'cancel'),
             ('court_id', 'in', self.court_ids.ids), ('sports_activity', 'in', self.sports_ids.ids),('slot_id','in',self.slot_ids.ids)])
        if data:
            raise UserError(
                'There are already booked some records for game courts. Do cancel all manually and try again')

        else:
            res = super(CourtBlocking, self).create(vals)
            return res

    def action_draft(self):
        self.state = 'draft'

    def _check_availability(self, date, court, slot):
        slot_val = self.env['sports.slot'].browse(slot)
        block_sunday = slot_val.block_sunday
        cleaning_block = slot_val.cleaning_block
        if block_sunday and date.weekday() == 6:
            return True
        if cleaning_block and date.weekday() != 6:
            return True



        today = datetime.today().date()
        multi_block = self.search([
            ('court_ids', 'in', [court]),
            ('state', 'in', ['in_progress', 'done']),
            ('is_multiple_date', '=', True),
            # ('block_line_ids.end_date', '>=', date),
        ])
        # if multi_block and (court in multi_block.court_ids.ids) and (slot in multi_block.slot_ids.ids):
        #     return True
        # ******commented on oct 19*******
        # if date in multi_block.mapped('block_line_ids').mapped('start_date') and date in multi_block.mapped('block_line_ids').mapped('end_date'):
        #     if multi_block and (court in multi_block.court_ids.ids) and (slot in multi_block.slot_ids.ids):
        for block_line in multi_block.mapped('block_line_ids'):
            if block_line.blocked_days:
                selected_days = block_line.blocked_days.split(',')
                if ((block_line.start_date <= date) and (date <= block_line.end_date)) and (date.strftime('%a').lower() in selected_days):
                    if multi_block and (court in multi_block.court_ids.ids) and (slot in block_line.block_id.slot_ids.ids):
                        return True
            else:
                if ((block_line.start_date <= date) and  (date <= block_line.end_date)):
                    if multi_block and (court in multi_block.court_ids.ids) and (slot in block_line.block_id.slot_ids.ids):
                        return True

        blocks = self.search([
            ('from_date', '<=', date),
            ('to_date', '>=', date),
            ('court_ids', 'in', [court]),
            ('state', 'in', ['in_progress', 'done'])
        ])
        if blocks and (court in blocks.court_ids.ids) and (slot in blocks.slot_ids.ids):
            return True
        return False

    @api.model
    def court_block_expiring(self):
        block = self.env['court.blocking'].sudo().search([('to_date', '<', date.today())])
        if block:
            for i in block:
                i.state = 'done'


class CourtBookingLines(models.Model):
    _name = 'court.block.lines'
    _description = 'Court Blocking Lines'

    start_date = fields.Date('Block Date')
    end_date = fields.Date('End Date')
    block_id = fields.Many2one('court.blocking', 'Block Id')
    blocked_days = fields.Selection([
        ('mon', 'Monday'),
        ('tue', 'Tuesday'),
        ('wed', 'Wednesday'),
        ('thu', 'Thursday'),
        ('fri', 'Friday'),
        ('sat', 'Saturday'),
        ('sun', 'Sunday')
    ], string='Blocked Days')

    @api.onchange('start_date', 'end_date')
    def onchange_dates(self):
        # if self.start_date:
            # for rec in self:
            #     if rec.start_date < date.today():
            #         raise ValidationError(_('The "Start date" should be a date in the future or the present.'))
        if self.end_date:
            for rec in self:
                if rec.end_date < date.today():
                    raise ValidationError(_('The "End date" should be a date in the future or the present.'))
                if rec.start_date and rec.end_date:
                    if rec.start_date > rec.end_date:
                        raise ValidationError(_('The "End date" should be set to a date that comes after the start date.'))





