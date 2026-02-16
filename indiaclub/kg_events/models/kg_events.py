from datetime import datetime, timedelta, date, timezone

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools.safe_eval import pytz
from lxml import etree
from logging import getLogger
_logger = getLogger(__name__)


class KgEventEvent(models.Model):
    _inherit = 'event.event'

    preference = fields.Selection([('food', 'With Food'),
                                   ('non', 'Non Food'),
                                   ('beverage', 'Food With Beverages'),

                                   ], string='Preference')
    guest_event_type = fields.Selection([('party', 'Party'),
                                         ('event', 'Event'),
                                         ('club_event', 'Club Event'),
                                         ], string='Type of Event', default='event')
    package_id = fields.Many2one('event.packages', tracking=True)
    hall_id = fields.Many2many('event.halls')
    cancel_stage = fields.Boolean(related='stage_id.pipe_cancel', string='Cancel Stage', default=False)
    end_stage = fields.Boolean(related='stage_id.pipe_end', string='End Stage', default=False)
    reason = fields.Many2one('event.reasons', string='Reason for Cancelling')
    description = fields.Text(string='Description')
    booking_id = fields.Many2one('kg.events.bookings', string='Booking Id')
    guest_line_ids = fields.One2many('guest.registration', 'entry_reason_id')
    guest_line_ids = fields.One2many('guest.registration', 'entry_party_id')
    stage_id_related = fields.Boolean(related='stage_id.pipe_end')
    member_id = fields.Many2one('res.partner', string='Member')
    guest_no = fields.Integer(compute='compute_guest', string="Guests")
    # total_guest_count= fields.Integer(compute='compute_guest_count', string="Guests")
    venue_id = fields.Many2one('res.partner', string='Venue/Location')
    lunch = fields.Boolean(string='Lunch(10:00AM - 04:00PM)', default=False)
    dinner = fields.Boolean(string='Dinner(06:00PM - 11:45PM)', default=False)
    membership_no = fields.Char(related='member_id.membership_no')
    pax_no = fields.Integer(string='No of Pax')
    expected_pax = fields.Integer(string='Expected Pax')
    comments = fields.Text(string='Comments')
    payment_ids = fields.One2many('account.payment', 'event_id')
    invoice_ids = fields.One2many('account.move', 'event_id')
    invoice_id = fields.Many2one('account.move')
    payments_ids = fields.Many2many('account.payment', string='Payments')
    package_ids = fields.One2many('package.lines', 'event_id', string='Package Lines')
    additional_item_ids = fields.One2many('event.item.lines', 'event_id', string='Additional Item Lines')
    amount = fields.Float(string="Amount", store=False)
    contact_no = fields.Char(string="Contact No")
    # contact_id = fields.Many2one('res.partner', string='Contact Person')
    function_task_ids = fields.One2many('function.task', 'kg_event_id', string='Function Task')
    setup_notes = fields.Char(string="SetUp Notes")
    board_display = fields.Char(string="Board Display")
    booking_source = fields.Char(string="Booking Source")
    venue_rental = fields.Float(string="Venue Rental", default=0.0)
    fnb_charges = fields.Float(string="Total Amount", compute='compute_fnb_charges_per_pax', store=True)
    # fnb_charges_per_pax = fields.Float(string="F&B Charges Per Pax")
    event_sequence = fields.Char(string="Event Code", copy=False, readonly=True, index=True,
                                 default=lambda self: _('New'))
    client = fields.Char(string="Client Name")
    client_address = fields.Char(string="Client Address")
    partner_id = fields.Many2one('res.partner', string='Customer', copy=False)
    related_payment_state = fields.Selection(related='payment_ids.state', store=True, )
    related_invoice_state = fields.Selection(related='invoice_id.state', store=True, )
    trn_no = fields.Char(string="TRN No.")
    payment_ids = fields.One2many('account.payment', 'event_id')
    adv_invoice_reference = fields.Char(string='Advance Invoice Reference', compute='_compute_adv_invoice_reference')
    total_payment_amount = fields.Float(compute='_compute_total_payment_amount', string="Total Payment Amount")
    fnb_charges_per_pax = fields.Float(string='F&B Charges Per Pax',
                                       tracking=True)
    fnb_charges_per_pax_wo_tax = fields.Float(string='F&B Charges Per Pax W/O Tax', compute='_compute_fnb_per_pax_wo_tax',
                                       tracking=True, digits=(16,2))
    invoiced = fields.Boolean(string='Invoiced ?')
    tax_ids = fields.Many2many(
        comodel_name='account.tax',
        string="Taxes",
        compute='_compute_tax_ids', store=True, readonly=False, precompute=True,
        context={'active_test': False},
        check_company=True,
    )
    created_by = fields.Selection([('tarun', 'Tarun Subba'),
                                         ('peter', 'Peter'),
                                         ('dinesh', 'Dinesh'),
                                         ('jodhvir', 'Jodhvir'),
                                         ], string='Created By', default='')
    end_stage_copy = fields.Boolean(
        string="End Stage Copy",
        compute="_compute_end_stage_copy",
        store=True,
    )
    supervisor = fields.Selection([('tarun', 'Tarun Subba'),
                                   ('peter', 'Peter'),
                                   ('dinesh', 'Dinesh'),
                                   ('jodhvir', 'Jodhvir'),
                                   ], string='Supervisor', default='')



    def name_get(self):
        res = []
        for event in self:
            if event.name and event.event_sequence:
                name = event.event_sequence + ' ' + '- ' + event.name
                res.append((event.id, name))
            else:
                res.append((event.id, event.name))
        return res

    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        if args is None:
            args = []
        domain = ['|', ('name', operator, name), ('event_sequence', operator, name)]
        events = self.search(domain + args, limit=limit)
        return events.name_get()

    @api.depends('stage_id.pipe_end')
    def _compute_end_stage_copy(self):
        for rec in self:
            rec.end_stage_copy = bool(rec.stage_id.pipe_end)

    def write(self, vals):
        # Let admin or system writes pass
        if self.env.su or self.env.user.has_group('base.group_system') or self.env.user.has_group('account.group_account_manager'):
            return super().write(vals)
        if self.env.context.get('bypass_endstage_check'):
            return super().write(vals)

        for rec in self:
            # Only block if event already in end stage
            if rec.end_stage_copy and not vals.get('payment_ids'):
                raise UserError("You don’t have permission to modify an event that has already ended. Please contact the Administrator for assistance.")

        return super().write(vals)

    @api.depends('fnb_charges_per_pax')
    def _compute_tax_ids(self):
        """ Function to compute taxes for the event """
        for rec in self:
            # dubai_municipality_fee_tax = self.env['account.tax'].search([('name', '=', 'Municipality fee @7%')],
            #                                                             limit=1)
            taxes = self.env['account.tax'].search([('for_calculation', '=', True)])

            # taxes = self.env['account.tax']
            # if dubai_municipality_fee_tax:
            #     taxes |= dubai_municipality_fee_tax
            # if dubai_vat_5:
            #     taxes |= dubai_vat_5
            rec.write({
                'tax_ids': [(6, 0, taxes.ids)],
            })


    @api.depends('fnb_charges_per_pax', 'tax_ids')
    def _compute_fnb_per_pax_wo_tax(self):
        """ Function to compute fnb per pax w/o tax """
        for rec in self:
            if rec.fnb_charges_per_pax and rec.tax_ids:
                    # Compute tax breakdown
                    result = rec.tax_ids.compute_all_wo_round(
                        rec.fnb_charges_per_pax,
                        currency=rec.currency_id,
                        is_refund=False,
                    )
                    # "total_excluded" gives price without tax
                    rec.fnb_charges_per_pax_wo_tax = result['total_excluded']
            else:
                rec.fnb_charges_per_pax_wo_tax = False


    # Computed field that depends on the 'total' field of the related package
    @api.onchange('package_id')
    def _compute_fnb_charges_per_pax(self):
        for record in self:
            if record.package_id:
                record.fnb_charges_per_pax = record.package_id.total
            else:
                record.fnb_charges_per_pax = 0.0

    @api.depends('payment_ids')
    def _compute_total_payment_amount(self):
        for event in self:
            total = sum(payment.amount for payment in event.payment_ids)
            event.sudo().write({'total_payment_amount': total})

    @api.depends('payment_ids')
    def _compute_adv_invoice_reference(self):
        for event in self:
            if event.payment_ids:
                for pay in event.payment_ids.reconciled_invoice_ids:
                    event.sudo().write({
                        'adv_invoice_reference': pay.name,
                    })
            else:
                event.sudo().write({
                    'adv_invoice_reference': '',
                })

    @api.depends("fnb_charges_per_pax", "pax_no")
    def compute_fnb_charges_per_pax(self):
        for rec in self:
            rec.fnb_charges = rec.fnb_charges_per_pax * rec.pax_no

    # @api.onchange('package_id', 'package_id.total')
    # def _onchange_package_id(self):
    #     if self.package_id:
    #         self.fnb_charges_per_pax = self.package_id.total
    #         new_package_lines = [
    #             (0, 0,
    #              {'products_id': item.products_id.id,
    #               'display_type': item.display_type,
    #               'name': item.name,
    #               'qty': item.qty,
    #               'uom': item.uom,
    #               'price': item.price, }) for item in self.package_id.item_ids]
    #         existing_lines = self.package_ids.filtered(lambda line: line.products_id.id not in new_package_lines)
    #
    #         existing_lines.write({
    #             'qty': 0,
    #         })
    #         self.package_ids = [(5, 0, 0)] + new_package_lines

    @api.model
    def create(self, vals_list):
        # if self.env.user.has_group('event.group_event_user'):
        #     raise UserError(_("You do not have access to create an event."))
        if vals_list.get('event_sequence', _('New')) == _('New'):
            vals_list['event_sequence'] = self.env['ir.sequence'].next_by_code(
                'kg.event.icd.sequence') or _('New')
        record = super(KgEventEvent, self).create(vals_list)
        # package_id = self.env['event.packages'].browse(int(vals_list['package_id']))
        # if package_id:
        #     new_package_lines = [
        #         (0, 0,
        #          {'display_type': item.display_type,
        #           'name': item.name,
        #           'products_id': item.products_id.id,
        #           'qty': item.qty,
        #           'uom': item.uom.id,
        #           'price': item.price, }) for item in package_id.item_ids]
        #     existing_lines = record.package_ids.filtered(lambda line: line.products_id.id not in new_package_lines)
        #
        #     existing_lines.write({
        #         'qty': 0,
        #     })
        #     record.package_ids = [(5, 0, 0)] + new_package_lines

        return record

    @api.depends('guest_line_ids')
    def compute_guest(self):
        for ev in self:
            events = self.env['guest.registration'].search(
                [('entry_reason_id', '=', self.id)])
            party = self.env['guest.registration'].search(
                [('entry_party_id', '=', self.id)])
            if events:
                ev.guest_no = sum(events.mapped('guest_count'))
            else:
                ev.guest_no = sum(party.mapped('guest_count'))

    def _cron_guest_total(self):
        events = self.env['event.event'].search([])
        for event in events:
            event_end = event.date_end.date() + timedelta(days=1)
            today = datetime.today().date()
            if event_end == today:
                guest_total = sum(event.guest_line_ids.mapped('guest_count'))
                template_download_id = self.env.ref("kg_events.mail_template_guest_report")
                msg = '<p>Dear ' + str(event.organizer_id.name) + ',</p><br/>'
                msg += 'Total number of guests participated in the ' + str(event.name) + ' is ' + str(
                    guest_total) + '<br/><br/>'
                msg += '<br/><p style=font-size:10px;color:#dee2e6>This is an automated email from odoo ERP</p>'
                email_values = {'email_to': str(event.organizer_id.email), 'body_html': msg, }
                mail = event.env['mail.template'].browse(template_download_id.id).send_mail(event.organizer_id.id,
                                                                                            email_values=email_values,
                                                                                            force_send=True)

    @api.onchange('event_type_id')
    def onchange_event_template(self):
        for rec in self:
            rec.preference = rec.event_type_id.preference

    def action_create_final_invoice(self):
        """ Returns a wizard to enter supervisor """
        for event in self:
            update_account = True if not event.hall_id.event_account_id else False
            return {
                'name': _('Supervisor'),
                'res_model': 'supervisor.wizard',
                'view_mode': 'form',
                'context': {
                                'default_event_id': event.id,
                                'default_update_account': update_account,
                            },
                'target': 'new',
                'type': 'ir.actions.act_window',
            }

    def action_final_invoice(self, account=False):
        self = self.with_context(bypass_endstage_check=True)
        self.invoiced = True

        journal = self.env['account.journal'].sudo().search(
            [('type', 'in', ['bank', 'cash', 'sale'])],
            limit=1
        )

        # ----------------------------
        # FIXED: Choose correct account
        # ----------------------------
        if not self.hall_id:
            raise UserError("Please select a hall for the event!")

        hall_account = self.hall_id.event_account_id

        # Hall HAS an account → use it
        if hall_account:
            final_account = hall_account[0]

        # Hall DOES NOT HAVE an account → use account passed from wizard
        else:
            if not account:
                raise UserError(_("Hall has no account! Please select account in wizard."))
            final_account = account
        # ----------------------------

        if not journal:
            raise UserError(_("No bank or cash journal found. Please configure one."))

        invoice_line_vals = []
        product_taxes = self.package_id.item_ids.mapped('product_id.taxes_id')

        taxes = self.env['account.tax'].search([('is_final_invoice', '=', True)])

        # MAIN LINE
        invoice_line_vals.append((0, 0, {
            'name': self.name,
            'quantity': self.pax_no,
            'price_unit': self.fnb_charges_per_pax_wo_tax,
            'price_unit_wo_tax': self.fnb_charges_per_pax_wo_tax,
            'account_id': final_account.id,  # <-- FIXED HERE
            'tax_ids': [(6, 0, taxes.ids)],
        }))

        for additional_item_line in self.additional_item_ids:
            invoice_line_vals.append((0, 0, {
                'product_id': additional_item_line.products_id.id,
                'quantity': additional_item_line.qty,
                'price_unit': additional_item_line.price,
                'product_uom_id': additional_item_line.uom.id,
            }))

        invoice_vals = {
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id if self.partner_id else self.member_id.id,
            'event_id': self.id,
            'supervisor': self.supervisor,
            'journal_id': journal.id,
            'invoice_date': date.today(),
            'invoice_line_ids': invoice_line_vals,
        }

        invoice = self.env['account.move'].create(invoice_vals)

        # Step 2: Subtract advance payment BEFORE posting
        for existing_invoice in self.invoice_ids:
            if existing_invoice.move_type == 'out_invoice' and existing_invoice.amount_residual == 0:
                deduct_amt = min(existing_invoice.amount_total, invoice.amount_total)
                if deduct_amt > 0:
                    for line in existing_invoice.invoice_line_ids:
                        invoice.invoice_line_ids.create({
                            'move_id': invoice.id,
                            'name': _('Advance Payment (Deduct)'),
                            'quantity': 1.0,
                            'price_unit': -deduct_amt,
                            'account_id': line.account_id.id,
                            'tax_ids': [],
                        })
                        break

        invoice.action_post()
        self.with_context(bypass_endstage_check=True).write({'invoice_id': invoice.id})

        excess_advance = self.total_payment_amount - self.fnb_charges

        if excess_advance > 0:
            journal_payment = self.env['account.journal'].sudo().search([('code', '=', 'OTP')])
            self.env['account.payment'].create({
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'partner_id': self.partner_id.id if self.partner_id else self.member_id.id,
                'amount': excess_advance,
                'date': date.today(),
                'journal_id': journal_payment.id,
                'destination_account_id': self.partner_id.property_account_receivable_id.id,
                'ref': _('Excess Advance for Event %s') % self.name,
            }).action_post()

        return invoice.id


    def action_register_payment_event(self):
        self = self.with_context(bypass_endstage_check=True)
        if self.invoice_id and self.invoice_id.amount_residual_signed == 0:
            raise UserError(
                "You can't register a payment because there is nothing left to pay on the selected journal items.")
        default_partner_id = self.member_id.id if self.member_id else False
        if self.hall_id:
            for hall in self.hall_id:
                if not hall.hall_code:
                    raise UserError(f"Please Configure Code in Hall {hall.name}")
        if self.partner_id:
            default_partner_id = self.partner_id.id

        return {
            'name': _('Register Payment'),
            'res_model': 'payment.register.wizard',
            'view_mode': 'form',
            'context': {'default_event_id': self.id,
                        'default_partner_id': default_partner_id,
                        'default_amount': self.fnb_charges if not self.invoice_id else self.invoice_id.amount_residual_signed,
                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    @api.constrains('package_id', 'fnb_charges_per_pax')
    def onchange_package_id(self):
        """ Function to check whether the f&b per pax is defined """
        for rec in self:
            # if not self.env.user.has_group('event.group_event_manager'):
            if rec.fnb_charges_per_pax == 0.00:
                raise UserError("Please enter the F&B charges per pax!!")



    @api.constrains('date_begin', 'date_end', 'lunch', 'dinner')
    def _check_lunch_timing(self):
        for event in self:
            end_date = event.date_end
            start_dat = event.date_begin
            server_timezone = self.env.user.tz
            utc_datetime = fields.Datetime.from_string(end_date)
            start_utc_datetime = fields.Datetime.from_string(start_dat)
            server_datetime = utc_datetime.replace(tzinfo=pytz.utc).astimezone(pytz.timezone(server_timezone))
            start_server_datetime = start_utc_datetime.replace(tzinfo=pytz.utc).astimezone(
                pytz.timezone(server_timezone))
            formatted_datetime = server_datetime.strftime('%Y-%m-%d %H:%M:%S')
            start_formatted_datetime = start_server_datetime.strftime('%Y-%m-%d %H:%M:%S')
            end_date_new = datetime.strptime(formatted_datetime, '%Y-%m-%d %H:%M:%S')
            start_date_new = datetime.strptime(start_formatted_datetime, '%Y-%m-%d %H:%M:%S')

            if event.lunch:
                lunch_start = start_date_new.replace(hour=10, minute=0, second=0)
                lunch_end = start_date_new.replace(hour=16, minute=0, second=0)
                conflicting_lunch_events = self.env['event.event'].search([
                    ('lunch', '=', True),
                    ('id', '!=', event.id),
                ]).filtered(
                    lambda e: e.date_begin.date() == lunch_start.date() and any(
                        h.id in event.hall_id.ids for h in e.hall_id)
                )
                conflicting_lunch_date_events = self.env['event.event'].search([
                    ('lunch', '=', True),
                    ('date_begin', '<=', lunch_start),
                    ('date_end', '>=', lunch_end),
                    ('id', '!=', event.id),
                ]).filtered(
                    lambda e: any(h.id in event.hall_id.ids for h in e.hall_id)
                )

                if conflicting_lunch_events or conflicting_lunch_date_events:
                    raise ValidationError("There is already an event booked or confirmed during this time (lunch).")

            if event.dinner:
                dinner_start = start_date_new.replace(hour=18, minute=0, second=0)
                dinner_end = start_date_new.replace(hour=23, minute=45, second=0)
                conflicting_dinner_events = self.env['event.event'].search([
                    ('dinner', '=', True),
                    ('id', '!=', event.id),
                ]).filtered(
                    lambda e: e.date_begin.date() == dinner_start.date() and any(
                        h.id in event.hall_id.ids for h in e.hall_id)
                )

                conflicting_dinner_date_events = self.env['event.event'].search([
                    ('dinner', '=', True),
                    ('date_begin', '<=', dinner_start),
                    ('date_end', '>=', dinner_end),
                    ('id', '!=', event.id),  # Exclude the current event
                ]).filtered(
                    lambda e: any(h.id in event.hall_id.ids for h in e.hall_id)
                )

                if conflicting_dinner_events or conflicting_dinner_date_events:
                    raise ValidationError("There is already an event booked or confirmed during this time (dinner).")

    def action_postpone(self):
        return {
            'name': _('Event Postpone'),
            'res_model': 'event.postpone.wizard',
            'view_mode': 'form',
            'context': {'default_event_id': self.id,
                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_cancel(self):
        if self.booking_id:
            self.booking_id.state = 'cancel'
            self.booking_id.is_cancel = True
        return {
            'name': _('Cancel Event'),
            'res_model': 'event.cancel.wizard',
            'view_mode': 'form',
            'context': {'default_event_id': self.id,
                        },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_view_payments(self):
        if self.payment_ids:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Accounts',
                'view_mode': 'tree,form',
                'res_model': 'account.payment',
                'domain': [('id', 'in', self.payment_ids.ids)],
                'context': {'event_id': self.id}
            }

    def action_view_invoices(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accounts',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('id', 'in', self.invoice_ids.ids),
                       ('move_type', 'in', ['out_invoice', 'in_invoice'])],
            'context': {'event_id': self.id}
        }

    def get_guests(self):
        event = self.env['guest.registration'].search(
            [('entry_reason_id', '=', self.id)])
        party = self.env['guest.registration'].search(
            [('entry_party_id', '=', self.id)])
        if event:
            for data in event:
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Guest Registration',
                    'view_mode': 'tree,form',
                    'res_model': 'guest.registration',
                    'domain': [('entry_reason_id', '=', self.id)],
                    'context': "{'create': False}"
                }
        else:
            for data in party:
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'Guest Registration',
                    'view_mode': 'tree,form',
                    'res_model': 'guest.registration',
                    'domain': [('entry_party_id', '=', self.id)],
                    'context': "{'create': False}"
                }

    @api.model
    def get_halls_allowed_pax(self, selectedHallIds):
        if selectedHallIds:
            halls_ids = self.env['event.halls'].sudo().search([('id', 'in', selectedHallIds)])
            if halls_ids:
                max_allowed = sum(halls_ids.mapped('max_allowed'))
                return {'max_allowed': max_allowed, }

    def tz_datetime(self, year, month, day, hour, minute):
        user_tz = self.env.user.tz or pytz.utc
        tz = pytz.timezone(user_tz)

        return tz.localize(datetime(year, month, day, hour, minute)).astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def get_event_bookings_portal(self, dt, dat, lunch=False, dinner=False, hall_ids=None):
        dat1 = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S')
        dt_from = self.tz_datetime(dat1.year, dat1.month, dat1.day, dat1.hour, dat1.minute)
        dat2 = datetime.strptime(dat, '%Y-%m-%d %H:%M:%S')
        dt_to = self.tz_datetime(dat2.year, dat2.month, dat2.day, dat2.hour, dat2.minute)
        lunch_start = dt_from.replace(hour=10, minute=0, second=0, microsecond=0)

        lunch_end = dt_to.replace(hour=16, minute=0, second=0)
        dinner_start = dt_from.replace(hour=18, minute=0, second=0, microsecond=0)
        dinner_end = dt_to.replace(hour=23, minute=45, second=0)

        conflicting_events = self.env['event.event'].search([

            ('date_end', '>', dt_from),
            ('date_begin', '<', dt_to),
            ('hall_id', 'in', hall_ids) if hall_ids else [],
        ])
        if dt and dat:
            domain = []

            if lunch and (
                    lunch_start <= dt_from <= lunch_end or lunch_start <= dt_to <= lunch_end and conflicting_events.filtered(
                lambda e: e.lunch)):
                return True

            if dinner and (
                    dinner_start <= lunch_start <= dinner_end or dinner_start <= dt_to <= dinner_end and conflicting_events.filtered(
                lambda e: e.dinner)):
                return True

        return False


class KgEventType(models.Model):
    _inherit = 'event.type'

    preference = fields.Selection([
        ('food', 'With Food'),
        ('non', 'Non Food'),
        ('beverage', 'Food With Beverages'),
    ], string='Preference')


class EventStage(models.Model):
    _inherit = 'event.stage'

    pipe_start = fields.Boolean(string='Initial Stage')
    pipe_cancel = fields.Boolean(string='Cancel Stage')


class EventPackages(models.Model):
    _name = 'event.packages'

    name = fields.Char(string='Name')
    total = fields.Float(string='Total')
    item_ids = fields.One2many('event.package.line', 'package_id')

    @api.depends('item_ids.price')
    def _compute_total(self):
        for package in self:
            package.total = sum(package.item_ids.mapped('price'))


class EventPackageLine(models.Model):
    _name = 'event.package.line'

    package_id = fields.Many2one('event.packages')
    product_id = fields.Many2one('product.template', string='Product')
    products_id = fields.Many2one('product.product', string='Product')
    qty = fields.Float(string='Quantity')
    uom = fields.Many2one('uom.uom', 'Uom')
    price = fields.Float(string='Price', store=True)
    display_type = fields.Selection(
        selection=[
            ('line_section', "Section"),
            ('line_note', "Note"),
        ],
        default=False)
    name = fields.Text(string="Description")

    @api.onchange('products_id', 'qty')
    def _onchange_uom(self):
        for rec in self:
            if rec.products_id:
                rec.uom = rec.products_id.uom_id
                rec.price = rec.qty * rec.products_id.list_price


class EventHalls(models.Model):
    _name = 'event.halls'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string='Name')
    type_of_sitting = fields.Char(string='Type of Sitting')
    max_allowed = fields.Integer(string='Max No Allowed')
    company_id = fields.Many2one(comodel_name='res.company', required=True, index=True,
                                 default=lambda self: self.env.company)
    state = fields.Selection([('reserve', 'Reserved'),
                              ('cancel', 'Cancelled'),
                              ], string='State')
    event_account_id = fields.Many2one('account.account', string='Event Account')
    hall_code = fields.Char(string='Code')

    def get_event_bookings(self):
        for hall in self:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Events',
                'view_mode': 'tree,form',
                'res_model': 'event.event',
                'domain': [('hall_id', '=', hall.id)],
                'context': "{'create': False}"
            }


class EventCancelReasons(models.Model):
    _name = 'event.reasons'

    name = fields.Char(string='Reason')


class PackageLines(models.Model):
    _name = 'package.lines'

    event_id = fields.Many2one('event.event', string='Event')
    product_id = fields.Many2one('product.template', string='Product')
    products_id = fields.Many2one('product.product', string='Product')
    product_name = fields.Char(string='Temporary Product')
    qty = fields.Float(string='Quantity')
    uom = fields.Many2one('uom.uom', 'Uom')
    price = fields.Float(string='Price')
    display_type = fields.Selection(
        selection=[
            ('line_section', "Section"),
            ('line_note', "Note"),
        ],
        default=False)
    name = fields.Text(string="Description")

    @api.onchange('products_id', 'qty')
    def _onchange_uom(self):
        for rec in self:
            if rec.products_id:
                rec.uom = rec.products_id.uom_id
                rec.price = rec.qty * rec.products_id.list_price


class EventItemLines(models.Model):
    _name = 'event.item.lines'

    event_id = fields.Many2one('event.event', string='Event')
    product_id = fields.Many2one('product.template', string='Product')
    products_id = fields.Many2one('product.product', string='Product')
    qty = fields.Float(string='Quantity')
    uom = fields.Many2one('uom.uom', 'Uom')
    price = fields.Float(string='Price', store=True)

    @api.constrains('products_id', 'qty')
    @api.onchange('products_id', 'qty')
    def _onchange_uom(self):
        for rec in self:
            if rec.products_id:
                rec.price = rec.qty * rec.products_id.list_price


class KgFunctionTask(models.Model):
    _name = 'function.task'

    date_from = fields.Datetime('From')
    date_till = fields.Datetime('Till')
    task = fields.Char('Task')
    note = fields.Char('Note')
    department_id = fields.Many2one('hr.department', 'Department')
    kg_event_id = fields.Many2one('event.event')
