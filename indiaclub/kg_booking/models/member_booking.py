from ast import literal_eval

from dateutil.utils import today

from odoo import _, api, fields, models
from odoo.tools.misc import format_date

from odoo.exceptions import ValidationError, UserError
import datetime
from datetime import date, timedelta, time
from odoo.tools import is_html_empty
from odoo.tools.misc import clean_context, get_lang

import pytz
import logging

_logger = logging.getLogger(__name__)


class BookingApproval(models.Model):
    _name = 'booking.approval'
    _inherit = ['mail.thread', 'mail.activity.mixin']


class MemberBooking(models.Model):
    _name = 'member.booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']


class MemberApproval(models.Model):
    _name = 'member.approval'
    _description = 'Member Booking'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', copy=False, readonly=True, index=True, default=lambda self: _('New'))
    member_id = fields.Many2one('res.partner', string='Member', required=True)
    email = fields.Char(string='Email')
    # member_id = fields.Many2one('member.registration', string='Member')
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    sports_activity = fields.Many2one('sports.activity', string='Activity', required=True)
    gender = fields.Selection(
        [('male', 'Male'),
         ('female', 'Female'),
         ('others', 'Others'), ], string='Gender'
    )
    gsm = fields.Char(string='GSM')
    state = fields.Selection([
        ('pending', 'Pending'),
        ('approve', 'Confirmed'),
        ('completed', 'Completed'),
        ('reject', 'Rejected'),
        ('cancel', 'Cancelled'),
        ('expire', 'Expired'),
        ('show', 'Not Show')
    ], string="States", required=True, tracking=True, default='pending')

    date_from = fields.Date(string='Date of Play')
    date_to = fields.Date(string='Date To')
    slot_id = fields.Many2one('sports.slot', string='Slot', required=True,
                              domain="[('sports_id', '=', sports_activity)]")
    booking_date = fields.Datetime(string='Booking Date', default=fields.Datetime.now, readonly=True)
    datetime_from = fields.Datetime(string='Datetime(From)')
    datetime_to = fields.Datetime(string='Datetime(To)')
    membership_no = fields.Char('Membership No')
    no_members = fields.Char('No of Members Including Applicant')
    no_guests = fields.Char('No of Guests')
    hide = fields.Boolean(string='Hide')
    schedule_count = fields.Integer(string="Schedule Count", compute='get_schedule_count')
    court_id = fields.Many2one('sports.court', string='Court')
    penality_amount = fields.Float(string='Penalty Amount')
    penalty_product = fields.Many2one('product.product', "Product")
    sale_count = fields.Integer('Sale Count', compute='get_sale_count')
    is_fine_waived = fields.Boolean('Waived')
    waived_date = fields.Date('Waived Date')

    show_waive_fine_button = fields.Boolean(
        string="Show Waive Fine Button",
        compute="_compute_show_waive_fine_button",
        store=True
    )

    @api.depends('is_fine_waived')
    def _compute_show_waive_fine_button(self):
        for rec in self:
            sale_orders = self.env['sale.order'].sudo().search([
                ('booking_id', '=', rec.id),
                ('state', '!=', 'cancel')
            ])

            # show only if sale order exists, not paid, and fine not already waived
            rec.show_waive_fine_button = bool(
                sale_orders.filtered(
                    lambda s: not all(inv.payment_state in ('paid', 'in_payment')
                                      for inv in s.invoice_ids if inv.state == 'posted')
                )
            ) and not rec.is_fine_waived

    @api.constrains('member_id')
    def validation_non_renewal(self):
        if self.member_id:
            member = self.member_id
            if member.membership_validity and member.membership_validity < fields.Date.today():
                raise UserError('Membership is not renewed, so you cannot book any slots')



    def action_waive_fine(self):
        for rec in self:
            sale_orders = self.env['sale.order'].sudo().search([
                ('booking_id', '=', rec.id),
                ('state', '!=', 'cancel')
            ])

            for sale in sale_orders:
                paid = all(inv.payment_state in ('paid', 'in_payment') for inv in sale.invoice_ids if
                           inv.state == 'posted')

                if not paid or not sale.invoice_ids:
                    try:
                        for inv in sale.invoice_ids.filtered(
                                lambda i: i.payment_state not in ('paid', 'in_payment')):
                            inv.button_cancel()

                        sale._action_cancel()

                        rec.is_fine_waived = True
                        rec.waived_date = fields.Date.today()

                        sale.message_post(
                            body=_(
                                "Sale order automatically canceled due to waived fine for booking %s.") % rec.name
                        )

                        if sale.partner_id.email:
                            mail_values = {
                                'subject': _("Court Booking Fine Waived - %s") % rec.name,
                                'body_html': f"""
                                    <p>Dear {sale.partner_id.name},</p>
                                    <p>Dear Member, your court booking fine dated 
                                    <strong>{fields.Date.today().strftime('%d/%m/%Y')}</strong> 
                                    has been waived off. Thank you.</p>
                                    <p>Best regards,<br/>
                                    {self.env.company.name}</p>
                                """,
                                'email_to': sale.partner_id.email,
                            }
                            self.env['mail.mail'].sudo().create(mail_values).send()

                    except Exception as e:
                        raise UserError(_("Error cancelling sale order %s: %s") % (sale.name, str(e)))
                else:
                    raise ValidationError('Fine Already Paid')

    @api.model
    def _cron_mark_not_show(self):
        try:
            bookings_to_update = self.env['member.approval'].search([
                ('state', 'in', ['approve']),
                ('datetime_from', '<=', datetime.datetime.now() - timedelta(minutes=15)),
            ]).filtered(
                lambda x: x.date_from == fields.Date.today() or x.date_from == fields.Date.today() - timedelta(days=1))
            for booking in bookings_to_update:
                booking.write({'state': 'show'})

            bookings_to_update_penalty = self.env['member.approval'].search([
                ('state', '=', 'show'),
            ])
            # for bookings in bookings_to_update_penalty:
            bookings_to_update_penalty.action_not_show()
        except Exception as e:
            _logger.error(f"Error in _cron_mark_not_show: {e}")

    def get_sale_count(self):
        for rec in self:
            sch_data = rec.env['sale.order'].search([('booking_id', '=', rec.id), ('state', '!=', 'cancel')])
            rec.sale_count = len(sch_data)

    def get_sale_order(self):
        if self.sale_count == 1:
            sch_data = self.env['sale.order'].search([('booking_id', '=', self.id), ('state', '!=', 'cancel')])
            return {
                'type': 'ir.actions.act_window',
                'name': 'Sale Order',
                'view_mode': 'form',
                'res_model': 'sale.order',
                'res_id': sch_data.id,
                'views': [(False, 'form')],
                'domain': [('booking_id', '=', self.id)],

            }
        else:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Sale Order',
                'view_mode': 'tree,form',
                'res_model': 'sale.order',
                'domain': [('booking_id', '=', self.id), ('state', '!=', 'cancel')],
                'context': "{'create': False}"
            }

    def get_schedule_count(self):
        for rec in self:
            sch_data = rec.env['activity.schedule'].search([('booking_id', '=', self.id), ('state', '!=', 'cancel')])
            rec.schedule_count = len(sch_data)

    @api.onchange('member_id')
    def onchange_member(self):
        for res in self:
            res.membership_no = res.member_id.membership_no
            res.gender = res.member_id.gender
            res.email = res.member_id.email
            res.gsm = res.member_id.phone

    @api.onchange('sports_activity')
    def get_sports_court(self):
        if self.sports_activity:
            for rec in self:
                return {'domain': {'court_id': [('id', 'in', rec.sports_activity.court_ids.ids)]}}

    @api.onchange('date_from')
    def onchange_datefrom(self):
        if self.date_from:
            today = fields.Date.today()
            if self.date_from < today:
                raise UserError(_("You cannot create a booking for previous date"))
            start_date = str(self.date_from)
            end_date = str(self.booking_date)
            d1 = datetime.datetime.strptime(start_date, '%Y-%m-%d')
            d2 = datetime.datetime.strptime(end_date, '%Y-%m-%d %H:%M:%S')
            d3 = abs((d2 - d1).days)
            user = self.env.user
            has_group = user.has_group("kg_booking_portal.booking_extension_user")
            if not has_group:
                if d3 > 15:
                    raise UserError(_("Advance Booking is only possible up to 15 days"))

    @api.onchange('slot_id', 'date_from')
    def onchange_slot_id(self):
        today = fields.Date.today()
        if self.date_from and self.date_from == today:
            hours = int(self.slot_id.from_time)
            minutes = int((self.slot_id.from_time - hours) * 60)
            dt_fromtime = time(hours, minutes)
            now = (fields.Datetime.now() + timedelta(hours=5, minutes=30)).time()
            if dt_fromtime < now:
                raise UserError("You cannot create a booking for a slot that is already over!")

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

    def get_games(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Games',
            'view_mode': 'form',
            'res_model': 'sports.activity',
            'res_id': self.sports_activity.id,
            'views': [(False, 'form')],
            'domain': [('sports_activity', '=', self.id)],
            'context': "{'create': False}"
        }

    def get_court(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Games',
            'view_mode': 'form',
            'res_model': 'sports.activity',
            'views': [(False, 'form')],
            'context': "{'create': False}"
        }

    @api.constrains('date_from', 'date_to', 'member_id', 'slot_id')
    def check_slot(self):
        all_members = self.member_id
        all_slots = self.search([
            ('date_from', '<', max(self.mapped('date_to'))),
            ('date_to', '>', min(self.mapped('date_from'))),
            ('member_id', 'in', all_members.ids),
            ('id', 'not in', self.ids),
            ('state', 'not in', ['cancel', 'reject']),
        ])
        for slot in self:
            domain = [
                ('date_from', '<', slot.date_to),
                ('date_to', '>', slot.date_from),
                ('id', '!=', slot.id),
                ('state', 'not in', ['cancel', 'reject']),
            ]
            member_ids = (slot.member_id).ids
            search_domain = domain + [('member_id', 'in', member_ids)]
            conflicting_slots = all_slots.filtered_domain(search_domain)
            if conflicting_slots:
                conflicting_slots_list = []
                slots_only_have_uid = bool(slot.member_id)
                slots_states = dict(conflicting_slots.fields_get(allfields=['state'])['state']['selection'])
                for conflicting_slot in conflicting_slots:
                    conflicting_slots_data = {}
                    conflicting_slots_data['member_name'] = conflicting_slot.member_id.name
                    conflicting_slots_data['date_from'] = format_date(self.env,
                                                                      min(conflicting_slot.mapped('date_from')))
                    conflicting_slots_data['date_to'] = format_date(self.env,
                                                                    min(conflicting_slot.mapped('date_to')))
                    conflicting_slots_data['state'] = slots_states[conflicting_slots.state]
                    if conflicting_slots.member_id.user_id.id != self.env.uid:
                        slots_only_have_uid = False
                    if conflicting_slots_data not in conflicting_slots_list:
                        conflicting_slots_list.append(conflicting_slots_data)
                if not conflicting_slots_list:
                    return
                conflicting_slots_strings = []
                if slots_only_have_uid:
                    for conflicting_slots_data in conflicting_slots_list:
                        conflicting_slots_string = _('From %(date_from)s To %(date_to)s - %(state)s',
                                                     date_from=conflicting_slots_data['date_from'],
                                                     date_to=conflicting_slots_data['date_to'],
                                                     state=conflicting_slots_data['state'])
                        conflicting_slots_strings.append(conflicting_slots_string)
                    raise ValidationError(_('You can not have two games that overlap on the same day.'))

    def action_reject(self):
        self.write({'state': 'reject'})

    def action_schedule_activity(self):
        if self.date_from and self.slot_id:
            self.write({'state': 'approve'})
            datefrom = self.date_from

            dt_fromtime = self.combine_slot_time(datefrom, self.slot_id.from_time)
            dt_totime = self.combine_slot_time(datefrom, self.slot_id.to_time)

            self.env['activity.schedule'].create({
                'booking_id': self.id,
                'activity_id': self.sports_activity.id,
                'member_id': self.member_id.id,
                'date_from': datefrom,
                'date_to': datefrom,
                'membership_no': self.member_id.membership_no,
                'gsm': self.gsm,
                'gender': self.gender,
                'slot_id': self.slot_id.id,
                'court_id': self.court_id.id,
                'booking_date': self.booking_date,
                'datetime_from': dt_fromtime,
                'datetime_to': dt_totime,
            })

            template_download_id = self.env.ref("kg_booking.email_template_schedules")
            booking_dt = self.booking_date
            if booking_dt:
                msg = '<p>Dear ' + str(self.member_id.name) + ',</p><br/>'
                msg += '<p>We are pleased to confirm your court booking at India Club for the following details:</p><br/>'
                msg += 'Sport Name : ' + str(self.sports_activity.activity) + '</p>'
                msg += 'Booking Date : ' + str(self.date_from) + '</p>'
                msg += 'Time Slot : ' + str(self.slot_id.slot) + '</p>'
                msg += 'Court Number : ' + str(self.court_id.name) + '</p>'
                msg += '<p>We hope you have an enjoyable and fulfilling experience at our facilities. Should you have any questions or need further assistance, feel free to reach out at 043371112 or admin@indiaclubdubai.com.</p><br/><br/>'
                msg += '<p>Thank you for choosing India Club, and we look forward to seeing you on ' + str(
                    self.date_from) + '.</p><br/>'
                email_values = {'email_to': str(self.email), 'body_html': msg, }
                self.env['mail.template'].browse(template_download_id.id).send_mail(self.id, email_values=email_values)

    def action_not_show(self):
        for rec in self:
            template_download_id = self.env.ref("kg_booking.email_template_schedules_not_show")
            penalty_product_price = self.env['ir.config_parameter'].sudo().get_param('kg_booking.product_selling_price')
            if penalty_product_price:
                rec.penality_amount = penalty_product_price
                prod = self.env['ir.config_parameter'].sudo().get_param('penalty_product', self.penalty_product)
                product = self.env['product.template'].sudo().browse(literal_eval(prod)).product_variant_id
                if product.id:
                    sale_order_exists = self.env['sale.order'].search([
                        ('booking_id', '=', rec.id),
                        ('state', 'in', ['sale', 'done', 'cancel', 'draft'])
                    ])
                    if not sale_order_exists:
                        sale_id = self.env['sale.order'].create({
                            'partner_id': rec.member_id.id,
                            'booking_id': rec.id,
                            'is_penality': True,
                            'order_line': [(0, 0, {
                                'product_id': product.id,
                                'name': product.name,
                                'price_unit': rec.penality_amount,
                                'product_uom_qty': 1,
                            })]
                        })

        self.write({'state': 'show'})
        self.env['kg.notification'].create({
            'name': "Booking Marked as No Show",
            'type': 'user_noti',
            'description': f"Your booking {self.name} was marked as 'No Show'. Please contact us if you have any questions.",
            'state': 'un_read',
            'member_id': self.member_id.id if self.member_id else False,
        })

    def action_previous(self):
        self.write({'state': 'pending'})

    def get_schedules(self):
        if self.schedule_count == 1:
            sch_data = self.env['activity.schedule'].search([('booking_id', '=', self.id), ('state', '!=', 'cancel')])
            return {
                'type': 'ir.actions.act_window',
                'name': 'Activity Schedule',
                'view_mode': 'form',
                'res_model': 'activity.schedule',
                'res_id': sch_data.id,
                'views': [(False, 'form')],
                'view_id': self.env.ref("kg_booking.view_activity_schedule_form"),
                'domain': [('booking_id', '=', self.id)],

            }
        else:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Activity Schedule',
                'view_mode': 'calendar,tree,form',
                'res_model': 'activity.schedule',
                'domain': [('booking_id', '=', self.id), ('state', '!=', 'cancel')],
                'context': "{'create': False}"
            }

    def action_cancel(self):
        date_now = str(fields.Datetime.now())
        date_from = str(self.datetime_from)
        template_download_id = self.env.ref("kg_booking.email_template_schedules_cancel")
        booking_diff = self.datetime_from - fields.Datetime.now()
        total_hrs = booking_diff.total_seconds() / 3600.0
        booking_dte = date_from
        print(total_hrs,'totalllllllllllllllllllll')
        if total_hrs > 24.0:
            if booking_dte:
                msg = '<p>Dear ' + str(self.member_id.name) + ',</p><br/>'
                msg += 'We regret to inform you that we have received your cancellation request for the booking with the following details:' + '.<br/><br/>'
                msg += 'Booking Reference Number:' + str(self.name) + '.<br/>'
                msg += 'Booking Date:' + str(self.booking_date) + '.<br/>'
                msg += 'Booking Time:' + str(self.slot_id.slot) + '.<br/><br/>'
                msg += 'Your Booking ' + str(self.name) + ' is cancelled successfully ' + '.<br/><br/>'
                msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
                email_values = {'email_to': str(self.email), 'body_html': msg, }
                self.env['mail.template'].browse(template_download_id.id).send_mail(self.id, email_values=email_values)

            self.write({'state': 'cancel'})
            sch_data = self.env['activity.schedule'].search([('booking_id', '=', self.id)])
            sch_data.action_cancel()

            self.env['kg.notification'].create({
                'name': f"Booking {self.name} cancelled for {self.member_id.name}",
                'type': 'user_noti',
                'description': f"Booking reference {self.name} has been cancelled successfully.",
                'state': 'un_read',
                'member_id': self.member_id.id if self.member_id else False,

            })
        else:
            if not self.env.user.has_group('base.group_system'):
                print('hai')

                prod = self.env['ir.config_parameter'].sudo().get_param('penalty_product', self.penalty_product)
                product = self.env['product.template'].sudo().browse(literal_eval(prod)).product_variant_id
                if product.id:
                    sale_id = self.env['sale.order'].create({
                        'partner_id': self.member_id.id,
                        'booking_id': self.id,
                        'is_penality': True,
                        'require_payment': True,
                        'order_line': [(0, 0, {
                            'product_id': product.id,
                            'name': product.name,
                            'price_unit': product.list_price,
                            'product_uom_qty': 1,
                            'qty_delivered': 1,
                        })]
                    })
                    journal = self.env['account.journal'].search([('name', '=', 'Tax Invoices')], limit=1)
                    link = sale_id._compute_link(sale_id)
                    msg = '<p>Dear ' + str(self.member_id.name) + ',</p><br/>'
                    msg += 'We regret to inform you that we have received your cancellation request for the booking with the following details:' + '.<br/><br/>'
                    msg += 'Booking Reference Number:' + str(self.name) + '.<br/>'
                    msg += 'Booking Date:' + str(self.booking_date) + '.<br/>'
                    msg += 'Booking Time:' + str(self.slot_id.slot) + '.<br/><br/>'
                    msg += 'As per our cancellation policy, any cancellation made less than 24 hours before the booking time will incur a penalty charge of [penalty_amount]. Unfortunately, your cancellation request falls under this category and we will have to charge you the penalty amount.' + '.<br/><br/>'
                    msg += 'Please note that the penalty amount will be deducted from the payment method used for the original booking. If there are any issues with the payment, we will contact you for further clarification.' + '.<br/><br/>'
                    msg += 'We apologize for any inconvenience this may have caused and hope that you will consider booking with us again in the future.' + '.<br/><br/>'
                    msg += 'Your Payment Link is given below please use this link for your payment.' + '.<br/>'
                    msg += str(link) + '.<br/><br/>'
                    msg += 'Best regards,' + '.<br/>'
                    msg += str(self.env.user.name) + '.<br/>'

                    msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
                    email_values = {'email_to': str(self.email), 'body_html': msg, }
                    self.env['mail.template'].browse(template_download_id.id).send_mail(self.id,
                                                                                        email_values=email_values,
                                                                                        force_send=True)
                    self.write({'state': 'cancel'})
                    sch_data = self.env['activity.schedule'].search([('booking_id', '=', self.id)])
                    sch_data.action_cancel()

                    self.env['kg.notification'].create({
                        'name': f"Booking {self.name} cancelled for {self.member_id.name}",
                        'type': 'user_noti',
                        'description': f"Booking reference {self.name} has been cancelled successfully.",
                        'state': 'un_read',
                        'member_id': self.member_id.id if self.member_id else False,

                    })
                else:
                    raise UserError('Choose a penalty product to cancel the booking after 24 hours')

            else:
                self.write({'state': 'cancel'})
                sch_data = self.env['activity.schedule'].search([('booking_id', '=', self.id)])
                sch_data.action_cancel()

                self.env['kg.notification'].create({
                    'name': f"Booking {self.name} cancelled for {self.member_id.name}",
                    'type': 'user_noti',
                    'description': f"Booking reference {self.name} has been cancelled successfully.",
                    'state': 'un_read',
                    'member_id': self.member_id.id if self.member_id else False,

                })

    def action_restore(self):
        self.write({'state': 'pending',
                    'is_fine_waived':False,})

    def slot_validation(self):
        datefrom = self.datetime_from
        dateto = self.datetime_to

        delta = dateto - datefrom
        for n in range(delta.days + 1):
            dt = datefrom + timedelta(days=n)

            dt_fromtime = self.combine_slot_time(dt, self.slot_id.from_time)
            dt_totime = self.combine_slot_time(dt, self.slot_id.to_time)
            all_members = self.member_id
            activity_schedule = self.env['activity.schedule'].search([('member_id', '=', self.member_id.id)])
            slots = activity_schedule.search([('datetime_from', '<', dt_totime),
                                              ('datetime_to', '>', dt_fromtime),
                                              ('member_id', 'in', all_members.ids),
                                              ('id', 'not in', self.ids),
                                              ])
            if slots:
                raise ValidationError(_('You can not have two games that overlap on the same day.'))

    # def write(self, vals):
    #     if 'member_id' in vals:
    #         print(vals.get('member_id'))
    #         member = self.env['res.partner'].browse(int(vals['member_id']))
    #         if member.membership_validity < fields.Date.today():
    #             raise UserError('Membership is not renewed, so you cannot book any slots')

    @api.model
    def create(self, vals):
        if vals['member_id']:
            member = self.env['res.partner'].browse(int(vals['member_id']))
            vals['gender'] = member.gender
            vals['gsm'] = member.phone
            vals['membership_no'] = member.membership_no
        prev_bookings = self.env['member.approval'].search(
            [('sports_activity', '=', vals['sports_activity']),
             ('state', 'not in', ['completed', 'cancel', 'expire', 'show']),
             ('member_id', '=', vals['member_id'])])
        # if member.membership_validity < fields.Date.today():
        #     raise UserError('Membership is not renewed, so you cannot book any slots')
        if prev_bookings:
            raise UserError('You are not allowed to book new slots without completing previous bookings')
        else:
            prev_bookings_dep = self.env['member.approval'].search(
                [('sports_activity', '=', vals['sports_activity']),
                 ('state', 'not in', ['completed', 'cancel', 'expire', 'show']),
                 ('member_id.parent_id', '=', vals['member_id'])])
            if prev_bookings_dep:
                raise UserError(
                    'You are not allowed to book new slots without completing previous bookings of your primary member')

        vals['name'] = self.env['ir.sequence'].next_by_code('booking.approval') or _('New')
        request = super(MemberApproval, self).create(vals)
        request.action_schedule_activity()
        request.onchange_datefrom()
        request.email = request.member_id.email
        request.gender = request.member_id.gender
        request._portal_ensure_token()
        self.env['kg.notification'].create({
            'name': f"New booking created for {request.member_id.name}",
            'type': 'user_noti',
            'description': f"A new booking has been created for {request.member_id.name} with booking reference {request.name}.",
            'state': 'un_read',
            'member_id': self.member_id.id if self.member_id else False,

        })

        return request

    def _cron_booking_expiry(self):
        data = self.env['member.approval'].search([])
        for rec in data:
            dateto = rec.date_to

            date_today = datetime.datetime.today().date()
            if dateto < date_today:
                rec.write({'state': 'expire'})

    @api.model
    def website_get_court(self, activity):
        if activity:
            sports = self.env['sports.activity'].sudo().search([('id', '=', activity)])
            return {'domain': {'court_id': [('id', 'in', sports.court_ids.ids)]}}

    @api.model
    def get_website_values(self, val):
        if val:
            member_id = self.env['res.partner'].sudo().search([('id', '=', val)])
            return {'company_id': member_id.company_id.id,
                    'gender': member_id.gender,
                    'email': member_id.email,
                    'membership_no': member_id.membership_no}

    @api.model
    def website_get_datetime(self, slot, dt1, dt2):
        if slot:
            sports_slot = self.env['sports.slot'].sudo().search([('id', '=', slot)])
            slot_time = datetime.timedelta(hours=float(sports_slot.from_time))
            slot_time_to = datetime.timedelta(hours=float(sports_slot.to_time))
            slot1 = str(slot_time)
            slot2 = str(slot_time_to)
            datefrom = dt1
            dateto = dt2
            s1 = str(datefrom) + ' ' + slot1
            s2 = str(dateto) + ' ' + slot2
            return {'date1': s1,
                    'date2': s2, }


class SportsActivity(models.Model):
    _name = 'sports.activity'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'activity'

    image_1920 = fields.Binary(string='Image', attachment=True, widget="image")
    activity = fields.Char(string='Activity', required=True)
    activity_type = fields.Selection([
        ('games', 'Games'),
        ('internal', 'Internal Games'),
    ], string='Activity Type')
    court_ids = fields.Many2many('sports.court')
    court_game = fields.One2many('sports.court', 'activity_id')
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    slot_ids = fields.One2many('sports.slot', 'sports_id', string="Slot Details")
    sequence = fields.Char(string="Sequence", default="New", readonly=True, required=True)
    handle_seq = fields.Char(string="Handle Seq")
    active = fields.Boolean(default=True)
    show_in_booking_portal = fields.Boolean(string='Court Booking')

    def create_booking(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": 'member.approval',
            "views": [[False, "form"]],
        }

    def view_booking(self):
        bookings = self.env['member.approval'].sudo().search([('sports_activity', '=', self.id)])
        return {
            'name': _(str(self.activity) + '- Bookings'),
            'res_model': 'member.approval',
            'view_mode': 'tree,form',
            "context": {"create": False},
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', bookings.ids)],
        }

    def view_schedules(self):
        schedules = self.env['activity.schedule'].sudo().search([('activity_id', '=', self.id)])
        return {
            'name': _(str(self.activity) + '- Schedules'),
            'res_model': 'activity.schedule',
            'view_mode': 'tree,form',
            'type': 'ir.actions.act_window',
            "context": {"create": False},
            'domain': [('id', 'in', schedules.ids)],
        }

    def get_sports_edit_url(self, booking_date):
        return '/court/booking/submit?activity=' + self.id + '&booking_date=' + booking_date

    @api.model
    def create(self, vals):
        vals['sequence'] = self.env['ir.sequence'].next_by_code('sports.activity.seq') or _('New')
        request = super(SportsActivity, self).create(vals)
        return request


class SportsCourt(models.Model):
    _name = 'sports.court'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Court', required=True)
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    activity_id = fields.Many2one('sports.activity')
    game_ids = fields.One2many('member.approval', 'court_id')
    sequence = fields.Char(string="Sequence", default="New", readonly=True, required=True)
    handle_seq = fields.Char(string="Handle Seq")
    active = fields.Boolean(default=True)

    @api.model
    def create(self, vals):
        vals['sequence'] = self.env['ir.sequence'].next_by_code('sports.court.seq') or _('New')
        request = super(SportsCourt, self).create(vals)
        return request
