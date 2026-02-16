# -*- coding: utf-8 -*-

from datetime import timedelta, tzinfo, time, date, datetime
from ast import literal_eval
import dateutil
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api
from odoo import exceptions, _
from odoo.exceptions import Warning, UserError, ValidationError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
import calendar

from odoo.tools.safe_eval import json


# Booking From
class PropertyBooking(models.Model):
    _name = 'property.booking'
    _description = "Property Booking"
    _inherit = ['approval.mixin', 'mail.thread']

    def unlink(self):
        state = self.state
        if state in ('done', 'cancel'):
            raise ValidationError("You can Delete in Draft State Only")
        return super(PropertyBooking, self).unlink()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('property.booking') or 'New'
        return super(PropertyBooking, self).create(vals_list)

    name = fields.Char(string="Booking Ref.", copy=False, readonly=True, index=True, default='New')
    state = fields.Selection([('draft', 'Draft'), ('done', 'Booked'), ('cancel', 'Canceled'), ], string='Status',
                             readonly=True, copy=False, index=True, default='draft')
    date = fields.Date(string="Date", required=True, help="Booking Date", default=fields.Date.context_today)
    book_from = fields.Date(string="Booking From", help="From Date")
    book_to = fields.Date(string="Booking To", help="To Date")
    con_type = fields.Many2one('property.con.type', string="Type")

    customer_id = fields.Many2one('res.partner', string="Customer", required=True, help="Customer Name")
    amount = fields.Monetary(string="Amount", help="Booking Amount")
    company_id = fields.Many2one('res.company', string="Company", required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string='Currency', related='company_id.currency_id')
    move_id = fields.Many2one('account.move', string="Journal Entry", tracking=True)
    user_id = fields.Many2one('res.users', string='Salesman', index=True, tracking=True,
                              default=lambda self: self.env.user)
    build_id = fields.Many2one('property.master', string="Building")
    unit_ids = fields.Many2many('property.unit', 'rel_booking_unit', 'booking_id', 'unit_id', string="Units")
    generate_entries = fields.Boolean(string='Generate Entries')
    cancellation_reason = fields.Text("Reason for Cancellation", readonly=True)
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    amount_mode = fields.Selection(string='Mode', selection=[('monthly', 'Monthly'), ('yearly', 'Yearly')],
                                   default='monthly')
    remarks = fields.Text("Remarks")

    def done(self):
        if self.is_done == False:
            raise UserError(_("Please get the Booking Approved before posting"))
        if not self.build_id or not self.unit_ids.id:
            raise UserError(_("Please select a Property and Unit before Posting"))
        receipt_journal_id = self.env['account.journal'].search(
            [('id', '=', self.env['ir.config_parameter'].sudo().get_param('property_management.receipt_journal_id'))])
        journal_id = receipt_journal_id
        partner_id = self.customer_id if self.customer_id else False
        journal_account_id = False
        if journal_id:
            journal_account_id = journal_id.default_account_id.id
        partner_account_id = False
        if partner_id:
            partner_account_id = partner_id.property_account_receivable_id.id
            partner_id = partner_id.id
        name = self.name
        amount = self.amount
        date = self.date
        move_vals = {'journal_id': journal_id.id, 'date': date, 'ref': name + _(' :: ') + str(self.customer_id.name)}
        move_line = []
        if journal_id and partner_account_id:
            bank_line_vals = (0, 0,
                              {'account_id': journal_account_id, 'partner_id': partner_id, 'name': name, 'credit': 0.0,
                               'debit': amount})
            customer_line_vals = (0, 0, {'account_id': partner_account_id, 'partner_id': partner_id, 'name': name,
                                         'credit': amount, 'debit': 0.0})
            move_line.append(bank_line_vals)
            move_line.append(customer_line_vals)
            move_vals['line_ids'] = move_line
            move_pool = self.env['account.move']
            move = move_pool.create(move_vals)
            move_id = move.id
            move.action_post()
            self.write({'move_id': move_id, 'state': 'done'})
            for rec in self:
                rec.unit_ids.write({'state': 'occupied'})
        else:
            raise ValidationError("Account/Jounral not set !!!!")

    def cancel(self):
        self.write({'state': 'cancel'})

    def reset_to_draft(self):
        self.write({'state': 'draft'})


class PropertyContract(models.Model):
    _name = 'property.contract'
    _description = "Property Contract"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'approval.mixin']
    _order = "con_date desc"

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)

    def revert_process(self):
        date = self.date_stop
        account_line = self.account_line
        account_detail_line = self.account_detail_line
        for line in account_line:
            revenue = line.revenue
            line.deffered_revenue = revenue

        for a_line in account_detail_line:
            revenue = a_line.revenue
            a_line.deffered_revenue = revenue

    def od_update_property_on_payment_lines(self):

        contract_ids = self.search([])
        for cont in contract_ids:
            for line in cont.payment_line:
                property_id = line.cont_id.build_id and line.cont_id.build_id.id
                line.property_id = property_id

    def od_update_payment_status(self):
        contract_ids = self.search([])
        for cont in contract_ids:
            for line in cont.payment_line:
                if line.kg_state == 'draft' and line.cont_id.state == 'cancel':
                    line.kg_state = 'cancel'
                if line.move_id:
                    line.kg_state = 'posted'

    def od_update_revenue_status(self):
        contract_ids = self.search([])
        for cont in contract_ids:
            for line in cont.account_line:
                if line.kg_state == 'draft' and line.cont_id.state == 'cancel':
                    line.kg_state = 'cancel'
                if line.move_id:
                    line.kg_state = 'posted'

    def generate_revenue_only(self):
        contract_id = self.id

        wiz_obj = self.env['contract.revenue.calculation.wizard'].create({'contract_id': contract_id, 'name': 'wizard'})
        wiz_obj.generate_contract_revenue()
        self.rent_round_off()

    def get_next_month_date(self, d1, start_count):
        d1 = datetime.strptime(str(d1)[:10], '%Y-%m-%d')
        d1 = d1 + relativedelta(months=start_count)
        return d1

    def merge_samemonthline_revenue(self):
        contract = self
        revenue_lines = contract.account_line
        same_ids = []
        for line in revenue_lines:
            desc = line.desc
            unit_id = line.unit_id and line.unit_id.id
            cont_id = line.cont_id and line.cont_id.id
            same_ids = []
            same_month_lines = self.env['property.cont.account'].search(
                [('unit_id', '=', unit_id), ('cont_id', '=', cont_id), ('desc', '=', desc), ('id', 'not in', same_ids)])

            tot_amount = 0

            new_date = False
            desc = ''
            if len(same_month_lines) > 1:

                for s_line in same_month_lines:
                    new_date = self.get_month_day_range(s_line.date)[1]
                    tot_amount = tot_amount + s_line.revenue
                    same_ids.append(s_line)
                    desc = ":" + s_line.date
                self.env['property.cont.account'].create(
                    {'revenue': tot_amount, 'unit_id': unit_id, 'cont_id': cont_id, 'date': new_date, 'desc': desc})
                for ids in same_ids:
                    ids.unlink()
                    ids.dummy()
                contract.dummy()

    def get_min_cond(self, date, free):
        start_dt = datetime.strptime(date, "%Y-%m-%d")
        new_date = start_dt + timedelta(days=free)

        return new_date

    def dummy(self):
        for rec in self:
            return True

    @api.depends('unit_line')
    def _get_no_of_units(self):
        unit_ids = []

        if self.unit_line:
            for unit in self.unit_line:
                unit_ids.append(unit.id)

        self.no_of_units = len(unit_ids)

    def get_add_month(self, date):
        start_dt = datetime.strptime(date, "%Y-%m-%d")
        start_dt = start_dt + relativedelta(months=+1)

        return start_dt

    def get_month_day_range(self, date):
        date = datetime.strptime(date, "%Y-%m-%d")
        last_day = date + relativedelta(day=1, months=+1, days=-1)
        first_day = date + relativedelta(day=1)
        return str(first_day)[:10], str(last_day)[:10]

    def get_month_days(self, cal_month_s, cal_month_e):
        if isinstance(cal_month_s, date):
            cal_month_s = cal_month_s.strftime("%Y-%m-%d")
        if isinstance(cal_month_e, date):
            cal_month_e = cal_month_e.strftime("%Y-%m-%d")

        d1 = datetime.strptime(cal_month_s, "%Y-%m-%d")
        d2 = datetime.strptime(cal_month_e, "%Y-%m-%d")
        val = abs((d2 - d1).days) + 1
        return val

    def get_no_of_months(self, date1, date2):
        no_of_months = 0
        while (date1 < date2):
            no_of_months = no_of_months + 1
            date1 = datetime.strptime(date1, "%Y-%m-%d")
            date1 = str(date1 + relativedelta(months=+1))[:10]
        return no_of_months

    def get_con_start_date(self, date1):
        date1 = date1
        date1 = str(date1 + relativedelta(days=+1))[:10]
        return date1

    def get_con_end_date(self, date1):
        start_dt = datetime.strptime(str(date1), "%Y-%m-%d")
        rent_dt = start_dt + relativedelta(years=1)
        rent_dt = rent_dt + relativedelta(days=-1)
        new_date = rent_dt.strftime("%Y-%m-%d")
        return new_date

    def generate_revenue_lines(self):
        total_value = self.total_value
        contract_start_date = self.date_start
        contract_date_stop = self.date_stop

        free_unit_mth = 0
        for unit_line in self.unit_line:
            free_unit_mth = unit_line.free_unit_mth
        new_start_date = self.get_min_cond(contract_start_date, free_unit_mth)

        next_date = str(new_start_date)[:10]
        no_of_months = self.get_no_of_months(next_date, contract_date_stop)
        if no_of_months < 0:
            no_of_months = 1
        amt_ditributed = float(total_value) / float(no_of_months)

        while next_date < contract_date_stop:
            mo_start_date = self.get_month_day_range(next_date)[0]
            mo_end_date = self.get_month_day_range(next_date)[1]
            cal_month_s = mo_start_date
            cal_month_e = mo_end_date
            no_of_days = self.get_month_days(cal_month_s, cal_month_e)
            amt_ditributed = float(float(amt_ditributed) / float(no_of_days)) * float(no_of_days)
            if next_date > mo_start_date:
                cal_month_s = next_date
            #            if next_date > cal_month_e:
            #                cal_month_e = next_date
            diff_days = self.get_month_days(cal_month_s, cal_month_e)
            amt_ditributed = float(total_value) / float(no_of_months)
            amt_ditributed = float(float(amt_ditributed) / float(no_of_days)) * float(diff_days)
            mo_start_date = self.get_month_day_range(next_date)[0]
            mo_end_date = self.get_month_day_range(next_date)[1]

            vals = {'revenue': amt_ditributed,
                    'name': (datetime.strptime(next_date, "%Y-%m-%d")).strftime("%B"),
                    'date': next_date,
                    'cont_id': self.id
                    }
            self.env['property.cont.account'].create(vals)
            next_date = str(self.get_add_month(next_date))[:10]

    def unlink(self):
        for rec in self:
            state = rec.state
            if state in ('progres', 'done', 'cancel'):
                raise ValidationError("You can Delete in Draft State Only")
        return super(PropertyContract, self).unlink()

    def generate_rent_lines(self):
        #        self.env['property.agree.rent'].create({'date_from':self.date_start,'date_to':})
        if self.is_done == False:
            raise UserError(_("Please get the Contract Approved before Proceeding"))
        if not self.unit_line:
            raise UserError(
                _("Unable create rent lines without Units."))
        wiz_obj = self.env['contract.rent.generation.wiz'].create({'contract_id': self.id, 'name': 'wizard'})
        wiz_obj.generate_contract_rent()
        return True

    @api.depends('date_start', 'date_stop')
    def get_dates(self):
        if self.date_start and self.date_stop:
            d0 = date.today()
            d1 = self.date_start
            d2 = self.date_stop
            t_days = (d2 - d1).days
            if d0 < d1:
                self.progress = 0
            if d0 > d2:
                self.progress = 100
            if d0 > d1 and d0 < d2:
                f_days = (d0 - d1).days
                if f_days and t_days > 0:
                    self.progress = (float(f_days) / float(t_days)) * 100.0
            else:
                self.progress = 0
        else:
            self.progress = 0

    @api.depends('unit_line')
    def _get_unit_state(self):
        res = ''
        if self.unit_line:
            for line in self.unit_line:
                if line.is_avail == 'occup':
                    res = 'Unit Not Available'
        self.unit_avail = res

    @api.depends('unit_line.unit_rent')
    def get_total_rent(self):
        for order in self:
            order_lines = order.unit_line.filtered(lambda x: x.cont_id)
            order.con_value = sum(order_lines.mapped('unit_rent'))

    @api.depends('rent_line.rent', 'date_start', 'date_stop')
    def get_total(self):
        self.total_value = sum(line.rent for line in self.rent_line)

    name = fields.Char(string="Contract Ref.", copy=False, readonly=True, index=True, default='Draft')
    state = fields.Selection(
        [('draft', 'Waiting Approval'), ('post', 'Approved'), ('progres', 'In Progress'), ('close', 'Closure'),
         ('done', 'Completed'), ('cancel', 'Terminated'), ('legal_case', "Legal Case"), ('closed', "Case closed")],
        string='Status', readonly=True,
        copy=False, index=True,
        default='draft')

    renew_id = fields.Many2one('property.contract', string="Renew")
    con_date = fields.Date(string="Date", required=True, help="Contract Date")
    date_start = fields.Date(string="Contract Start Date", required=True, help="From Date", tracking=True)
    date_stop = fields.Date(string="Contract End Date", required=True, help="To Date", tracking=True)
    month_count = fields.Integer(string="Months", required=True, default=0)
    free_month = fields.Integer(string="Free Month", help="Free Period")
    con_type = fields.Many2one('property.con.type', required=True, string="Type")
    municipality = fields.Char(string="Municipality")
    customer_id = fields.Many2one('res.partner', string="Customer", required=True, help="Customer Name")
    build_id = fields.Many2one('property.master', required=True, string="Property")
    floor_id = fields.Many2one('property.floor', string="Floor")
    floor_name_id = fields.Many2one('floor.master', string="Floor Name")
    unit_avail = fields.Char(string="Available", compute="_get_unit_state", default='')
    month_rent = fields.Float(string="Monthly Income", help="Monthly Rental Income")
    con_value = fields.Float(string="Yearly Rent", compute="get_total_rent")
    con_free_value = fields.Float(string="Cont Free Rent")
    total_value = fields.Float(string="Contract Value", help="Total Contract Value", compute="get_total", store=True)
    pay_count = fields.Integer(string="Installments", help="Number of Payments")
    dep_value = fields.Float(string="Deposit", help="Deposit Amount")
    progress = fields.Integer(string="Progress", required=False, default=0, compute="get_dates")
    user_id = fields.Many2one('res.users', string='Salesman', index=True, tracking=True,
                              default=lambda self: self.env.user)
    analytic_id = fields.Many2one('account.analytic.account', string="Analytic Account")
    move_id = fields.Many2one('account.move', string="Journal", tracking=True)
    is_terminate = fields.Boolean(string="Terminate")
    date_terminate = fields.Date(string="Termination Date", help="Date of Termination")
    booking_id = fields.Many2one('property.booking', string="Booking")
    booking_amt = fields.Float(string="Booking Amount")
    comm_perc = fields.Float(string="Commission %", help="Commission charged from Tenant", default=0)
    comm_rcvd = fields.Float(string="Commission", help="Commission charged from Tenant")
    agent_id = fields.Many2one('res.partner', string="Agent")
    agent_perc = fields.Float(string="Agent %", help="Agent Percentage", default=0)
    comm_paid = fields.Float(string="Commission Paid", help="Commission Paid to Agent")
    company_id = fields.Many2one('res.company', 'Company', index=True,
                                 default=lambda self: self.env['res.company']._company_default_get('flight.network'))
    agreement_l = fields.Html(string="T&C", tracking=True)
    agreement_r = fields.Html(string="T&C", tracking=True)
    rent_line = fields.One2many('property.cont.rent', 'cont_id', string="Rent")
    unit_line = fields.One2many('property.cont.unit', 'cont_id', string="Units")
    expense_line = fields.One2many('contract.expense.lines', 'contract_id', string="Expense")
    payment_line = fields.One2many('property.cont.payment', 'cont_id', string="Payment")
    account_line = fields.One2many('property.cont.account', 'cont_id', string="Account")
    account_detail_line = fields.One2many('property.cont.account.detail', 'cont_id', string="Account Detail")
    closure_line = fields.One2many('property.cont.closure', 'cont_id', string="Closure")
    settle_line = fields.One2many('property.cont.settle', 'cont_id', string="Settle")
    settle_ter_line = fields.One2many('property.settle', 'cont_id', string="Termination Settle")
    agree_print = fields.Selection([('both', 'Both'), ('left', 'Left'), ('right', 'Right')], string="Print Format",
                                   default='both')
    attachment_line = fields.One2many('property.cont.attachment', 'cont_id', string="Attachments")
    parking_slot = fields.Char(string="Parking Slot")
    comm_rec_move_id = fields.Many2one('account.move', string="Comm Rec journal", )
    comm_paid_move_id = fields.Many2one('account.move', string="Comm Paid Journal", )
    renewed = fields.Boolean('Renewed')
    no_of_units = fields.Integer(string="No.of Units", compute="_get_no_of_units")
    closure_generated = fields.Boolean(string="Closure Generated", default=False)
    settlement_entry = fields.Many2one('account.move', string="Settlement Entry")
    deposit_c_d = fields.Many2one('account.move', string="Deosit C/D")
    phone = fields.Char("Phone", related='customer_id.phone', readonly=False)
    currency_id = fields.Many2one('res.currency', string='Currency', related='company_id.currency_id')
    total_revenue = fields.Monetary('Total Revenue', currency_field='currency_id', compute="get_total_revenue")
    paid_revenue = fields.Monetary('Total Paid Revenue', currency_field='currency_id', compute="get_total_revenue")
    unpaid_revenue = fields.Monetary('Total Unpaid Revenue', currency_field='currency_id', compute="get_total_revenue")
    unit_ids = fields.Many2many('property.unit', string="Unit", compute="get_total_revenue")
    installment = fields.Integer(string="Installments", help="Number of Payments")
    is_legal_case = fields.Boolean(string="Legal Case", default=False)
    legal_case_reason = fields.Text(string="Reason for Legal Case")
    contract_end_date = fields.Date(string="Actual Contract End Date")
    is_residential = fields.Boolean(string="Is Residential", related='con_type.is_residential')
    invoice_count = fields.Integer(compute='compute_invoice_count')
    collection_count = fields.Integer(compute='compute_collection_count')
    total_rent = fields.Float(compute='compute_total_due')
    tax_amount = fields.Float(compute='compute_total_due')
    untaxed_amount = fields.Float(compute='compute_total_due')
    total_due = fields.Float(compute='compute_total_due')

    @api.depends('unit_line.tax_ids', 'unit_line.list_rent', 'unit_line.year_rent')
    def _compute_tax_totals(self):
        for order in self:
            if order.unit_line:
                order.tax_totals = self.env['account.tax']._prepare_tax_totals(
                    [x._convert_to_tax_base_line_dict() for x in order.unit_line],
                    self.env.company.currency_id,
                )

    @api.depends('unit_line')
    def compute_total_due(self):
        for rec in self:
            rec.total_rent = False
            rec.tax_amount = False
            rec.untaxed_amount = False
            rec.total_due = False
            rec.total_rent = sum(rec.unit_line.mapped('year_rent'))
            rec.tax_amount = sum(rec.unit_line.mapped('tax_amount'))
            rec.untaxed_amount = sum(rec.unit_line.mapped('untaxed_rent'))
            rec.total_due = sum(rec.account_line.mapped('move_id').mapped('amount_residual'))

            # rec.untaxed_amount = rec.tax_amount - rec.tax_amount

    def create_legal_case(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Legal Reason',
            'view_mode': 'form',
            'res_model': 'legal.case.reason',
            'target': 'new',
            'context': {'default_is_return': False}
        }

    def get_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Invoices',
            'view_mode': 'tree,form',
            'res_model': 'account.move',
            'domain': [('property_contract_id', '=', self.id), ('move_type', '=', 'out_invoice')],
            'context': "{'create': False}"
        }

    def compute_invoice_count(self):
        for record in self:
            record.invoice_count = self.env['account.move'].search_count(
                [('property_contract_id', '=', self.id), ('move_type', '=', 'out_invoice')])

    def get_collections(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Collections',
            'view_mode': 'tree,form',
            'res_model': 'account.payment',
            'domain': [('property_contract_id', '=', self.id)],
            'context': "{'create': False}"
        }

    def compute_collection_count(self):
        for record in self:
            record.collection_count = self.env['account.payment'].search_count(
                [('property_contract_id', '=', self.id)])

    def get_total_revenue(self):
        """
        Compute function to calculate total, paid and unpaid revenues
        :return:
        """
        for rec in self:
            rec.total_revenue = 0
            rec.paid_revenue = 0
            rec.unpaid_revenue = 0
            if rec.account_line:
                rec.total_revenue = sum(rec.account_line.mapped('revenue'))
                rec.paid_revenue = sum(rec.account_line.filtered(lambda x: x.kg_state == 'posted').mapped('revenue'))
                rec.unpaid_revenue = sum(rec.account_line.filtered(lambda x: x.kg_state == 'draft').mapped('revenue'))
            rec.unit_ids = [(6, 0, rec.unit_line.mapped('unit_id').ids)]

    @api.model_create_multi
    def create(self, vals_list):
        """Creating Contract sequence"""
        for vals in vals_list:
            if vals.get('name', _('Draft')) == _('Draft'):
                vals['name'] = self.env['ir.sequence'].next_by_code('property.contract') or _('Draft')
        res = super(PropertyContract, self).create(vals_list)
        receiver = self.env.ref('property_management.group_property_admin')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search(
            [('res_model', '=', 'property.contract')]).ids
        for user in receiver.users:
            res.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
            partners.append(user.partner_id.id)
        body = _(u'New contract ' + vals['name'] + ' created. Please check and approve.')
        res.message_post(body=body, partner_ids=partners)
        return res

    @api.constrains('free_month', 'con_value', 'pay_count', 'dep_value', 'comm_perc', 'comm_rcvd', 'agent_perc',
                    'comm_paid')
    def check_negative(self):
        if self.free_month < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.con_value < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.pay_count < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.dep_value < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.comm_perc < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.comm_rcvd < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.agent_perc < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")
        if self.comm_paid < 0:
            raise ValidationError("Please Enter Value Greater Than Zero !")

    @api.onchange('con_date')
    def date_onchange(self):
        if not self.date_start:
            self.date_start = self.con_date

    @api.onchange('customer_id')
    def customer_onchange(self):
        for rec in self:
            if rec.customer_id:
                return {
                    'domain': {
                        'renew_id': [
                            ('customer_id', '=', self.customer_id.id),
                            ('state', '=', 'done')
                        ]
                    }
                }

    @api.onchange('renew_id')
    def renew_id_onchange(self):
        renewal_contract = self.renew_id
        if renewal_contract:
            customer_id = renewal_contract.customer_id and renewal_contract.customer_id.id
            booking_id = renewal_contract.booking_id and renewal_contract.booking_id.id
            con_type = renewal_contract.con_type and renewal_contract.con_type.id
            build_id = renewal_contract.build_id and renewal_contract.build_id.id
            #        	analytic_id = renewal_contract.analytic_id and renewal_contract.analytic_id.id
            #            analytic_pool = self.env['account.analytic.account']
            #            analytic_val = {'name':name,'partner_id':customer_id,'use_tasks':True,}
            #            analytic = analytic_pool.create(analytic_val)
            parking_slot = renewal_contract.parking_slot
            name = renewal_contract.name
            dep_value = renewal_contract.dep_value
            booking_amt = renewal_contract.booking_amt
            user_id = renewal_contract.user_id and renewal_contract.user_id.id
            progress = renewal_contract.progress
            date = str(datetime.now())[:10]
            start_date = self.get_con_start_date(renewal_contract.date_stop)
            end_date = self.get_con_end_date(start_date)
            self.con_date = date
            self.customer_id = customer_id
            self.booking_id = booking_id
            self.con_type = con_type
            self.build_id = build_id
            self.parking_slot = parking_slot
            self.name = name
            self.dep_value = dep_value
            self.booking_amt = booking_amt
            self.user_id = user_id
            #        	self.analytic_id = analytic_id
            self.progress = progress
            self.date_start = start_date
            self.date_stop = end_date
            unit_line = renewal_contract.unit_line
            line_vals = []
            for line in unit_line:
                unit_id = line.unit_id and line.unit_id.id
                agree_id = self.id
                list_rent = line.list_rent
                floor_id = line.floor_id and line.floor_id.id
                duration = line.duration
                is_avail = line.is_avail
                net_area = line.net_area
                unit_sqft = line.unit_sqft
                percent = line.percent
                free_unit_mth = line.free_unit_mth
                year_rent = line.year_rent
                line_disc = line.line_disc
                unit_rent = line.unit_rent
                dict_vals = (
                    0, 0,
                    {'unit_id': unit_id, 'list_rent': 0, 'unit_rent': 0, 'unit_from': start_date, 'unit_to': end_date,
                     'floor_id': floor_id, 'duration': duration, 'is_avail': is_avail,
                     'percent': percent, 'unit_sqft': unit_sqft, 'net_area': net_area, 'line_disc': line_disc,
                     'year_rent': year_rent, 'free_unit_mth': free_unit_mth, 'unit_rent': unit_rent})
                line_vals.append(dict_vals)
            self.unit_line = line_vals

    @api.onchange('date_start', 'month_count', 'date_stop')
    def date_start_onchange(self):
        if self.date_start and self.month_count > 0:
            m_count = self.month_count
            date_from = self.date_start
            month_end = date_from + relativedelta(months=m_count)
            rent_end = month_end - relativedelta(days=1)
            self.date_stop = rent_end

    @api.onchange('comm_perc', 'con_value', 'agent_perc')
    def comm_agent_onchange(self):
        if self.comm_perc > 0 and self.con_value > 0:
            self.comm_rcvd = self.con_value * (self.comm_perc / 100)
        if self.agent_perc > 0 and self.con_value > 0:
            self.comm_paid = self.con_value * (self.agent_perc / 100)

    @api.onchange('booking_id')
    def booking_onchange(self):
        self.customer_id = self.booking_id.customer_id.id
        self.booking_amt = self.booking_id.amount

    # @api.onchange('build_id','floor_id','date_start','date_stop')
    # def cont_unit_onchange(self):
    #     self.unit_line.unlink()

    @api.onchange('con_type')
    def temlate_onchange(self):
        template_l = self.con_type.template_l
        template_r = self.con_type.template_r
        self.agreement_l = template_l
        self.agreement_r = template_r

    @api.onchange('comm_perc', 'agent_perc')
    def commission_onchange(self):
        if self.comm_perc > 0 and self.con_value > 0:
            self.comm_rcvd = self.con_value * (self.comm_perc / 100)
        if self.agent_perc > 0 and self.con_value > 0:
            self.comm_paid = self.con_value * (self.agent_perc / 100)

    def py_up_round(self, x):
        y = int(x)
        if x > y:
            y += 1
            return y
        else:
            return y

    def unit_lines(self):
        if len(self.unit_line) > 0:
            self.unit_line.search([('auto_line', '=', True)]).unlink()
        if len(self.payment_line) > 0:
            self.payment_line.unlink()
        if len(self.account_line) > 0:
            self.account_line.unlink()
        date = self.date_start
        con_year_rent = self.con_value
        res = []
        for rntline in self.rent_line:
            if rntline.date_from > date:
                rent = rntline.rent
                for lines in self.unit_line:
                    if not lines.auto_line:
                        amount = 0
                        if rent > 0 and con_year_rent > 0:
                            amount = (rent / con_year_rent) * lines.year_rent
                        res.append((0, 0, {
                            'unit_id': lines.unit_id,
                            'build_id': lines.build_id,
                            'floor_id': lines.floor_id,
                            'net_area': lines.net_area,
                            'unit_sqft': lines.unit_sqft,
                            'gross_area': lines.gross_area,
                            'unit_from': rntline.date_from,
                            'unit_to': rntline.date_to,
                            'date_from': lines.date_from,
                            'date_to': lines.date_to,
                            'is_avail': lines.is_avail,
                            'year_rent': amount,
                            'unit_rent': amount,
                            'auto_line': True,
                        }))
        self.unit_line = res

    def get_min_condate(self):
        i = []
        for line in self.unit_line:
            start_dt = datetime.strptime(line.unit_from, "%Y-%m-%d")
            free = line.free_unit_mth
            rent_dt = start_dt + timedelta(days=free)
            new_date = rent_dt.strftime("%Y-%m-%d")
            i.append(new_date)
        mindate = min(i)
        return mindate

    def year_rent_round_off(self):
        total = self.con_value
        line_total = sum(line.rent for line in self.rent_line)
        if total != line_total:
            max_id = max(line.id for line in self.rent_line)
            line_pool = self.env['property.cont.rent']
            line_obj = line_pool.browse(max_id)
            amount = total - line_total
            rent = line_obj.rent
            line_obj.write({'rent': rent + amount})

    def rent_round_off(self):
        total = sum(line.rent for line in self.rent_line)
        line_total = sum(round(line.revenue, 2) for line in self.account_line)
        line_unit_wise_totamt = sum(round(line.revenue, 2) for line in self.account_detail_line)
        if total != line_total:
            max_id = max(line.id for line in self.account_line)
            line_pool = self.env['property.cont.account']
            line_obj = line_pool.browse(max_id)
            amount = total - line_total
            revenue = line_obj.revenue
            line_obj.write({'revenue': revenue + amount, 'deffered_revenue': revenue + amount})

        if total != line_unit_wise_totamt:
            max_id = max(line.id for line in self.account_detail_line)
            line_pool = self.env['property.cont.account.detail']
            line_obj = line_pool.browse(max_id)
            amount = total - line_unit_wise_totamt
            revenue = line_obj.revenue
            line_obj.write({'revenue': revenue + amount, 'deffered_revenue': revenue + amount})

    def get_min_date(self, ds, free):
        start_dt = datetime.strptime(str(ds), "%Y-%m-%d")
        free = free
        rent_dt = start_dt + timedelta(days=free)
        new_date = rent_dt.strftime("%Y-%m-%d")
        return new_date

    def get_monthly_rent(self):
        total = self.total_value

        min_dt = self.date_start
        unit_line = self.unit_line
        for line1 in unit_line:
            min_dt = self.get_min_date(self.date_start, line1.free_unit_mth)
        dt_start = datetime.strptime(min_dt, "%Y-%m-%d")
        dt_stop = datetime.strptime(str(self.date_stop), "%Y-%m-%d")
        val = relativedelta(dt_stop, dt_start)
        months = (12 * (val.years) + (val.months + 1))

        month_rent = float(total) / float(months)
        for line in self.rent_line:
            line.month_rent = month_rent

    def acc_lines(self):
        if self.is_done == False:
            raise UserError(_("Please get the Contract Approved before Proceeding"))
        if len(self.rent_line) == 0:
            raise ValidationError("No Rent Line Available")
        if len(self.unit_line) == 0:
            raise ValidationError("No Unit Line Available")
        if len(self.payment_line) > 0:
            # self.payment_line.filtered(lambda pl: pl.kg_state != 'posted')
            for rec in self.payment_line.filtered(lambda pl: pl.kg_state != 'posted'):
                rec.unlink()
        if len(self.account_line) > 0:
            for rec in self.account_line.filtered(lambda al: al.kg_state != 'posted'):
                rec.unlink()
        loop = 0
        for rentline in self.rent_line:
            dt_from = datetime.strptime(str(rentline.date_from), "%Y-%m-%d")
            dt_to = datetime.strptime(str(rentline.date_to), "%Y-%m-%d")
            if not self.installment:
                self.installment = rentline.instal
            # installment = self.installment or 1
            installment = rentline.instal or 1 if not self.installment else self.installment
            total = rentline.rent
            rent = rentline.month_rent
            free_month = 0
            deposit = 0
            if loop == 0:
                free_month = self.free_month
                deposit = self.dep_value
            # Rent Start and End Check with Free Period
            rent_start = dt_from
            if free_month > 0:
                free_from = rent_start
                rent_start = rent_start + relativedelta(months=free_month)
                free_to = rent_start - relativedelta(days=1)
            rent_stop = dt_to

            # Start date analysis
            first_m_fday = dt_from.replace(day=1)
            first_m_end = dt_from + relativedelta(day=31)
            fm_diff = 0
            if first_m_fday != dt_from:
                fm_diff = ((first_m_end - dt_from).days) + 1

            # End date analysis
            last_m_fday = dt_to.replace(day=1)
            last_m_end = dt_to + relativedelta(day=31)
            lm_diff = 0
            if last_m_end != dt_to:
                lm_diff = ((dt_to - last_m_fday).days) + 1

            # Receipt Line Generation
            # receipt_journal_id = self.env['ir.default'].get('res.config.settings',
            #                                                        'receipt_journal_id')
        #     receipt_journal_id = self.env['account.journal'].browse(
        #         int(self.env['ir.config_parameter'].sudo().get_param(
        #             'property_management.receipt_journal_id'))).id
        #
        #     val = relativedelta(dt_to, dt_from)
        #     months = (12 * (val.years) + (val.months + 1))
        #     interval = months / installment
        #     mod_interval = divmod(months, installment)
        #     install_amt = total / installment
        #     res = []
        #     next_date = rent_start
        #     start = 1
        #
        #     for x in range(0, installment):
        #         if start == 1 and deposit > 0:
        #             booking = self.booking_amt
        #             if deposit > booking:
        #                 deposit = deposit - booking
        #                 inst_amt = install_amt
        #             else:
        #                 deposit = 0
        #                 inst_amt = install_amt - (booking - deposit)
        #             res.append((0, 0, {
        #                 'name': '00000',
        #                 'date': next_date,
        #                 'journal_id': receipt_journal_id,
        #                 'deposit': 0,
        #                 'amount': inst_amt,
        #                 'type': 'payment'
        #             }))
        #         else:
        #             if start > 1:
        #                 next_date = next_date + relativedelta(months=interval)
        #             res.append((0, 0, {
        #                 'name': '00000',
        #                 'date': next_date,
        #                 'journal_id': receipt_journal_id,
        #                 'deposit': 0,
        #                 'amount': install_amt,
        #                 'type': 'payment',
        #             }))
        #         start += 1
        #     self.payment_line = res
        # if deposit:
        #     vals = {
        #         'name': '00000',
        #         'date': dt_from,
        #         'journal_id': receipt_journal_id,
        #         'amount': deposit,
        #         'deposit': 0,
        #         'type': 'deposit',
        #         'cont_id': self.id
        #     }
        #     self.env['property.cont.payment'].create(vals)
        # if self.comm_paid:
        #     vals = {
        #         'name': '00000',
        #         'date': dt_from,
        #         'journal_id': receipt_journal_id,
        #         'amount': self.comm_paid,
        #         'deposit': 0,
        #         'type': 'commission_paid',
        #         'cont_id': self.id
        #     }
        #     self.env['property.cont.payment'].create(vals)
        #
        # if self.comm_rcvd:
        #     vals = {
        #         'name': '00000',
        #         'date': dt_from,
        #         'journal_id': receipt_journal_id,
        #         'amount': self.comm_rcvd,
        #         'deposit': 0,
        #         'type': 'commission_received',
        #         'cont_id': self.id
        #     }
        #     self.env['property.cont.payment'].create(vals)

        # Revenue lines Generation
        wiz_obj = self.env['contract.revenue.calculation.wizard'].create({'contract_id': self.id, 'name': 'wizard'})
        wiz_obj.generate_contract_revenue()
        self.rent_round_off()

    def validate(self):
        if self.is_done == False:
            raise UserError(_("Please get the Contract Approved before Proceeding"))
        if self.unit_avail:  # Unit Not Available
            raise ValidationError("Unit(s) not Available")
        if self.date_start > self.date_stop:
            raise ValidationError("End Date should not be lesser than Start Date")
        customer_id = self.customer_id and self.customer_id.id or False
        analytic_pool = self.env['account.analytic.account']
        plan_id = self.env['account.analytic.plan'].search([('company_id', '=', self.company_id.id)], limit=1)
        if plan_id:
            analytic_val = {'name': self.name, 'partner_id': customer_id, 'plan_id': plan_id.id}
        else:
            raise UserError("Analytic account plan is not Configured for the logged in User's Company")
        analytic = analytic_pool.create(analytic_val)

        if self.renew_id:
            self.write({'name': self.name, 'state': 'post', 'analytic_id': analytic.id})
        else:

            self.write({'name': self.name, 'analytic_id': analytic.id, 'state': 'post'})
        receiver = self.env.ref('property_management.group_property_manager')
        partners = []
        subtype_ids = self.env['mail.message.subtype'].search(
            [('res_model', '=', 'property.contract')]).ids
        for user in receiver.users:
            self.message_subscribe(partner_ids=[user.partner_id.id], subtype_ids=subtype_ids)
            partners.append(user.partner_id.id)
        body = _(u'Admin approves the contract ' + self.name + '. Please check and confirm.')
        self.message_post(body=body, partner_ids=partners)
        self.unit_line.write(
            {'date_from': self.date_start, 'date_to': self.date_stop, 'partner_id': self.customer_id.id})

        # task_user_id = self.env['ir.default'].get('res.config.settings', 'task_user_id')

    def post(self):
        unit_line = self.unit_line
        for u_line in unit_line:
            unit_id = u_line.unit_id and u_line.unit_id.id
            cont_id = u_line.cont_id and u_line.cont_id.id
            customer_id = u_line.cont_id.customer_id and u_line.cont_id.customer_id.id
            unit_rent = u_line.unit_rent
            date_start = u_line.cont_id.date_start
            date_stop = u_line.cont_id.date_stop
            u_line.unit_id.write({'contract_line': [(0, 0, {
                'contract_id': self.id,
                'contract_unit_id': u_line.id,

            })]})

            self.env['unit.rent.line'].create(
                {'unit_id': unit_id, 'cont_id': cont_id, 'customer_id': customer_id, 'date_from': date_start,
                 'date_to': date_stop, 'total_amount': unit_rent})
            u_line.unit_id.write({'state': 'occupied'})

        renew_id = self.renew_id
        old_analytic_id = self.renew_id and self.renew_id.analytic_id and self.renew_id.analytic_id.id or False

        old_mov_lines = False

        # defualt_journal_id = self.env['ir.default'].get('res.config.settings', 'defualt_journal_id') or 3
        defualt_journal_id = self.env['account.journal'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.defualt_journal_id'))).id
        # deffered_account_id = self.env['ir.default'].get('res.config.settings',
        #                                                         'deffered_account_id')
        deffered_account_id = self.env['account.account'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.deffered_account_id'))).id
        # deposit_account_id = self.env['ir.default'].get('res.config.settings',
        #                                                        'deposit_account_id')
        deposit_account_id = self.env['account.account'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.deposit_account_id'))).id
        # if old_analytic_id:

        #     old_mov_lines = self.env['account.move.line'].search([('account_id', '=', deposit_account_id)])
            # old_mov_lines = self.env['account.move.line'].search(
            #     [('analytic_account_id', '=', old_analytic_id), ('account_id', '=', deposit_account_id)])
        # cheque_account_id = self.env['ir.default'].get('res.config.settings', 'cheque_account_id')
        cheque_account_id = self.env['account.account'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.cheque_account_id'))).id
        # comm_recvd_id = self.env['ir.default'].get('res.config.settings', 'comm_recvd_id')
        comm_recvd_id = self.env['account.account'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.comm_recvd_id'))).id
        # comm_paid_id = self.env['ir.default'].get('res.config.settings', 'comm_paid_id')
        comm_paid_id = self.env['account.account'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.comm_paid_id'))).id
        payment_line = self.payment_line
        analytic_id = self.analytic_id and self.analytic_id.id or False
        journal_id = defualt_journal_id
        partner_id = self.customer_id and self.customer_id.id or False
        agent_payable_acc_id = self.agent_id and self.agent_id.property_account_payable_id and self.agent_id.property_account_payable_id.id

        name = self.name
        date = self.con_date
        amount = self.total_value
        deposit = self.dep_value
        total = amount
        line_ids = []
        recei_cust_acc_id = self.customer_id.property_account_receivable_id and self.customer_id.property_account_receivable_id.id
        for line in payment_line:
            move_line = []
            move_line_paid = []
            if line.type == 'commission_received' and line.id not in line_ids:
                line_ids.append(line.id)
                journal_id = line.journal_id and line.journal_id.id
                move_pool = self.env['account.move']
                move_vals = {'journal_id': journal_id, 'date': date,
                             'ref': name + _(' :: ') + str(self.customer_id.name)}
                # removed ''orchid_cc_id':cost_center'
                line1 = (0, 0,
                         {'account_id': recei_cust_acc_id, 'partner_id': partner_id,
                          'name': name, 'credit': 0.0, 'debit': line.amount})
                # removed ''orchid_cc_id':cost_center'
                line2 = (0, 0,
                         {'account_id': comm_recvd_id, 'partner_id': partner_id,
                          'name': name, 'credit': line.amount, 'debit': 0})
                move_line.append(line1)
                move_line.append(line2)

                move_vals['line_ids'] = move_line
                move = move_pool.create(move_vals)
                self.comm_rec_move_id = move.id
            if line.type == 'commission_paid' and line.id not in line_ids:
                line_ids.append(line.id)
                journal_id = line.journal_id and line.journal_id.id
                if not agent_payable_acc_id:
                    raise ValidationError("no agent defined or no account defined for agent")
                move_pool = self.env['account.move']
                move_vals_paid = {'journal_id': journal_id, 'date': date,
                                  'ref': name + _(' :: ') + str(self.agent_id.name)}
                # removed ''orchid_cc_id':cost_center'
                line_paid1 = (0, 0,
                              {'account_id': agent_payable_acc_id, 'partner_id': self.agent_id and self.agent_id.id,
                               'name': name, 'credit': line.amount, 'debit': 0,
                               })
                # removed ''orchid_cc_id':cost_center'
                line_paid2 = (0, 0, {'account_id': comm_paid_id, 'partner_id': self.agent_id and self.agent_id.id,
                                     'name': name, 'credit': 0,
                                     'debit': line.amount, })
                move_line_paid.append(line_paid1)
                move_line_paid.append(line_paid2)
                move_vals_paid['line_ids'] = move_line_paid
                move1 = move_pool.create(move_vals_paid)
                self.comm_paid_move_id = move1.id
        move_line = []
        move_vals = {}
        if deposit > 0:
            total = deposit
            # total = amount + deposit
        date = self.con_date
        move_vals = {'journal_id': journal_id, 'date': date, 'ref': name + _(' :: ') + str(self.customer_id.name)}


        # old_lines = []

        # if old_mov_lines:
        #     o_amt = 0
        #     for l in old_mov_lines:
        #         o_amt = o_amt + l.credit
        #         # removed ''orchid_cc_id':cost_center'
        #     od_debit = (0, 0, {'account_id': deposit_account_id, 'partner_id': partner_id,
        #                        'name': name, 'credit': 0.0, 'debit': o_amt})
        #     # removed ''orchid_cc_id':cost_center'
        #     od_credit = (0, 0, {'account_id': deposit_account_id, 'partner_id': partner_id,
        #                         'name': name, 'credit': o_amt, 'debit': 0.0})
        #
        #     old_lines.append(od_credit)
        #     old_lines.append(od_debit)
        #     if renew_id:
        #         j = self.env['account.move'].create(
        #             {'partner_id': partner_id, 'journal_id': journal_id, 'date': date, 'line_ids': old_lines, })
        #         j.action_post()
        #         self.deposit_c_d = j.id

        if journal_id and deposit_account_id:
            # removed ''orchid_cc_id':cost_center'
            deposit_line_deb_vals = (0, 0, {'account_id': deposit_account_id,
                                            'partner_id': partner_id,
                                            'name': name, 'credit': 0.0,
                                            'debit': total})
            # removed ''orchid_cc_id':cost_center'
            # defferd_line_vals = (0, 0, {'account_id': deffered_account_id,
            #                             'partner_id': partner_id,
            #                             'name': name,
            #                             'credit': amount})
            # removed ''orchid_cc_id':cost_center'
            deposit_line_vals = (0, 0, {'account_id': deposit_account_id,
                                        'partner_id': partner_id,
                                        'name': name,
                                        'credit': deposit})

            # move_line.append(defferd_line_vals)
            if deposit > 0:
                move_line.append(deposit_line_deb_vals)
                move_line.append(deposit_line_vals)
                move_vals['line_ids'] = move_line
                move_pool = self.env['account.move']
                move = move_pool.create(move_vals)
                move_id = move.id
                move.action_post()
                self.write({'move_id': move_id})
            self.write({'state': 'progres'})
            for unit in unit_line:
                unit.unit_id.state = 'occupied'
            if renew_id:
                renew_id.renewed = True
                renew_id.state = 'done'
        #                self.analytic_id = renew_id.analytic_id.id
        else:
            raise ValidationError("Account/Jounral not set !!!!")
        if self.is_legal_case:
            if not self.legal_case_reason:
                raise UserError("Please enter the Legal Case Reason")
            self.write({'state': 'legal_case'})
        if self.account_line:
            for revenue in self.account_line:
                revenue.revenue_move(revenue)

    def reset(self):
        self.write({'state': 'draft'})

    def get_month_day_range(self, date):
        date = datetime.strptime(date, "%Y-%m-%d")
        last_day = date + relativedelta(day=1, months=+1, days=-1)
        first_day = date + relativedelta(day=1)
        return str(first_day)[:10], str(last_day)[:10]

    def closure(self):
        closure_lines = self.env['property.cont.closure'].search([('cont_id', '=', self.id)])
        # old_lines = self.env['property.settle'].search([('cont_id', '=', self.id)])
        #
        # for ol in old_lines:
        #     ol.unlink()

        if self.date_terminate:
            account_lines = self.env['property.cont.account'].search(
                [('cont_id', '=', self.id), ('date', '<=', self.date_terminate), ('kg_state', '=', 'draft')])
            # od_start_date = self.get_month_day_range(self.date_terminate)[0]
            # od_end_date = self.get_month_day_range(self.date_terminate)[1]

            od_start_date = self.date_start
            od_end_date = self.date_stop
            corresponding_account_lines = self.env['property.cont.account'].search(
                [('cont_id', '=', self.id), ('date', '>=', od_start_date), ('kg_state', '=', 'draft'),
                 ('date', '<=', od_end_date)])
            corresponding_account_lines_detail = self.env['property.cont.account.detail'].search(
                [('cont_id', '=', self.id), ('date', '>=', od_start_date), ('date', '<=', od_end_date)])
            not_considering_lines_detail = self.env['property.cont.account.detail'].search(
                [('cont_id', '=', self.id), ('date', '>', od_end_date)])
            not_considering_lines = self.env['property.cont.account'].search(
                [('cont_id', '=', self.id), ('date', '>', od_end_date), ('kg_state', '=', 'draft')])
            if not_considering_lines:
                for ncl in not_considering_lines:
                    ncl.write({'deffered_revenue': 0})

            if not_considering_lines_detail:
                for ncld in not_considering_lines_detail:
                    ncld.write({'deffered_revenue': 0})

            if corresponding_account_lines_detail:
                for cald in corresponding_account_lines_detail:
                    line_date = cald.date
                    if self.date_terminate < line_date:
                        # x_days = self.get_month_days(od_start_date, self.date_terminate)
                        x_days = 30
                        x_amt = float(float(cald.revenue) / float(30)) * x_days
                        cald.write({'deffered_revenue': x_amt})
            for li in account_lines:
                revenue = li.revenue
                li.write({'deffered_revenue': revenue})
            if corresponding_account_lines:
                # line_date = corresponding_account_lines.date
                for corresponding_account_line in corresponding_account_lines:
                    line_date = corresponding_account_line.date
                    if self.date_terminate < line_date:
                        x_days = self.get_month_days(od_start_date, self.date_terminate)
                        x_amt = float(float(corresponding_account_line.revenue) / float(30)) * x_days
                        corresponding_account_line.write({'deffered_revenue': x_amt})

            final_account_lines = self.env['property.cont.account'].search([('cont_id', '=', self.id)])
            total_deffered = 0
            if final_account_lines:
                for fal in final_account_lines:
                    total_deffered = total_deffered + fal.deffered_revenue

            if self.dep_value or self.deposit_c_d:
                amount = self.dep_value
                if not amount:
                    move_line = self.env['account.move.line'].search(
                        [('move_id', '=', self.deposit_c_d.id), ('debit', '>', 0)])
                    if move_line:
                        move_line = move_line[0]
                    amount = move_line.debit
                self.env['property.settle'].create({'name': 'Security Deposit', 'amount': amount, 'cont_id': self.id})
            # bank_cash_type = self.env['account.account.type'].search([('name', '=', 'Bank and Cash')])
            # bank_cash_accounts_obj = self.env['account.account'].search([('user_type_id', '=', bank_cash_type[0].id)])
            bank_cash_accounts_obj = self.env['account.account'].search([('account_type', '=', 'asset_cash')])
            bank_cash_accounts = []
            bank_cash_amount = 0
            for acc in bank_cash_accounts_obj:
                bank_cash_accounts.append(acc.id)
            entries_related_bankcash_obj = self.env['account.move.line'].search(
                [('partner_id', '=', self.customer_id.id), ('debit', '>', 0),
                 ('account_id', 'in', bank_cash_accounts)])
            for entri in entries_related_bankcash_obj:
                bank_cash_amount = bank_cash_amount + entri.debit
            # self.env['property.settle'].create({'name': 'Bank/Cash', 'amount': bank_cash_amount, 'cont_id': self.id})
            # self.env['property.settle'].create({'name': 'Revenue', 'amount': total_deffered, 'cont_id': self.id})

        for closure_line in closure_lines:
            closure_line.unlink()
        analytic_id = self.analytic_id and self.analytic_id.id
        customer_id = self.customer_id and self.customer_id.id
        acc_ids = []
        cont_id = self.id
        if self.settle_ter_line:
            self.env['property.cont.closure'].create([
                {'account_id': settlement.account_id.id,
                 'balance': settlement.amount,
                 'name': settlement.name + " (Settlement)",
                 'cont_id': cont_id,
                 'generate_balance': 0} for settlement in self.settle_ter_line])
        # move_line_obj = self.env['account.move.line'].search([('partner_id', '=', customer_id)])
        move_line_obj = self.account_line.mapped('move_id.line_ids')
        for line in move_line_obj:
            acc_ids.append(line.account_id and line.account_id.id)
        acc_ids = list(set(acc_ids))
        # for acc in acc_ids:
        #     debit = 0
        #     credit = 0
        #     move_line = self.env['account.move.line'].search(
        #         [('partner_id', '=', customer_id), ('account_id', '=', acc),
        #          ('move_id.property_contract_id', '=', self.id), ('move_type', '=', 'out_invoice')])
        #     # move_line =  move_line_obj.filtered(lambda line: line.account_id.id == acc and line.move_type == 'out_invoice')
        #     for moveli in move_line:
        #         debit = debit + moveli.debit
        #         credit = credit + moveli.credit
        #     balance = debit - credit
        #
        #     self.env['property.cont.closure'].create(
        #         {'account_id': acc, 'balance': balance, 'name': '/', 'cont_id': cont_id,
        #          'generate_balance': 0})

        acc_rec = self.closure_line.filtered(lambda x: x.balance > 0)
        # if acc_rec:
        # acc_rec[0].balance += sum(self.settle_ter_line.mapped('amount'))

        self.closure_generated = True

        self.write({'state': 'close'})
        # cancelling remaining open invoices while closing contract
        [rec.move_id.button_cancel() for rec in self.account_line if rec.move_id.state == 'draft']

    def closure_confirm(self):
        closure_lines = self.env['property.cont.closure'].search([('cont_id', '=', self.id)])
        closure_unit_lines = self.env['property.cont.unit'].search([('cont_id', '=', self.id)])
        for unit_line in closure_unit_lines:
            unit_line.unit_id.write({'state': 'vacant'})
        # defualt_journal_id = self.env['ir.default'].get('res.config.settings',
        #                                                        'settlement_journal_id')
        defualt_journal_id = self.env['account.journal'].browse(
            int(self.env['ir.config_parameter'].sudo().get_param('property_management.settlement_journal_id'))).id
        if not defualt_journal_id:
            raise ValidationError("settlement journal not defined")

        # cost_center = self.build_id and self.build_id.orchid_cc_id and self.build_id.orchid_cc_id.id
        lines = []
        debit = 0
        credit = 0
        od_generate_balance = 0
        for closure_line in closure_lines:
            data = {}
            data['account_id'] = closure_line.account_id.id
            data['partner_id'] = self.customer_id.id
            data['name'] = self.analytic_id.name
            od_generate_balance = od_generate_balance + closure_line.generate_balance
            if closure_line.generate_balance < 0:
                data['debit'] = abs(closure_line.generate_balance)
                debit = debit + closure_line.generate_balance
            else:
                data['credit'] = closure_line.generate_balance
                credit = credit + closure_line.generate_balance

            if data.get('debit') or data.get('credit') > 0:
                lines.append((0, 0, data))

        unbalanced_amount = credit + debit
        if (unbalanced_amount) != 0:
            data = {}
            data['partner_id'] = self.customer_id.id
            data['name'] = self.analytic_id.name
            data['account_id'] = self.customer_id.property_account_receivable_id.id
            # data['orchid_cc_id'] = cost_center
            if (unbalanced_amount) < 0:
                data['credit'] = abs(unbalanced_amount)
            else:
                data['debit'] = unbalanced_amount
            if data.get('debit') or data.get('credit') > 0:
                lines.append((0, 0, data))
        if lines:
            result = self.env['account.move'].create(
                {'journal_id': defualt_journal_id, 'line_ids': lines})
            result.action_post()
            self.settlement_entry = result and result.id or None
        if self.is_legal_case:
            if not self.legal_case_reason:
                raise UserError("Please enter the Legal Case Reason")
            self.write({'state': 'legal_case'})
        elif self.is_terminate:
            for line in self.payment_line:
                if not line.move_id:
                    line.kg_state = 'cancel'

            for aline in self.account_line:
                if not aline.move_id:
                    aline.kg_state = 'cancel'
            self.write({'state': 'cancel'})
        else:
            self.write({'state': 'done'})
        if abs(od_generate_balance) > 0:
            payment_journal_id = self.env['ir.default'].get('res.config.settings',
                                                            'payment_journal_id')
            payment_journal_id = self.env['account.journal'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.payment_journal_id'))).id
            self.env['property.cont.payment'].create(
                {'cont_id': self.id, 'name': '00000', 'date': self.date_stop, 'amount': od_generate_balance,
                 'type': 'settlement', 'journal_id': payment_journal_id, 'cust_bank_id': False, 'deposit': 0})

    def set_to_draft(self):
        if self.settlement_entry:
            self.settlement_entry.unlink()
        self.state = 'progres'

    def action_show_cheque(self):
        action = self.env.ref('property_management.property_cheque_action').read()[0]
        domain = []
        domain.append(('cont_id', '=', self.id))
        action['domain'] = domain
        return action

    @api.constrains('unit_line')
    def _check_constriant(self):
        unit_lines = self.unit_line
        periodical = []

        for line in unit_lines:
            periodical.append(line.duration)
        periodical = list(set(periodical))
        if len(periodical) > 1:
            raise ValidationError(
                _("Invalid action, for one contract you can only choose either monthly or yearly wise"))

    def case_closed(self):
        self.write({'state': 'closed'})

    # @api.onchange('unit_line')
    # def onchange_unit(self):
    #     for rec in self:
    #         unit_ids = rec.unit_line.mapped('unit_id.id')
    #         units = self.env['property.unit'].search([('id', 'in', unit_ids)])
    #
    #         for unit in units:
    #             contract_vals = {
    #                 'contract_unit_id': unit.id,
    #                 'contract_id': rec.id,
    #             }
    #             existing_contract_line = unit.contract_line.filtered(
    #                 lambda line: line.contract_id.id == rec._origin.id and line.contract_unit_id.id == unit.id
    #             )
    #
    #             if existing_contract_line:
    #                 existing_contract_line.write(contract_vals)
    #             else:
    #                 contract_line_vals = {
    #                     'contract_id': rec._origin.id,
    #                     'contract_unit_id': unit.id,
    #                 }
    #                 self.env['history.of.contract'].create(contract_line_vals)


class PropertyContRent(models.Model):
    _name = 'property.cont.rent'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Contract Rent"
    _order = "date_from asc"

    date_from = fields.Date(string="Date From", tracking=True, required=True)
    date_to = fields.Date(string="Date To", tracking=True, required=True)
    month_count = fields.Integer(string="Days")
    percent = fields.Float(string="Percent")
    con_value = fields.Float(string="Yearly Rent")
    rent = fields.Float(string="Rent", tracking=True)
    month_rent = fields.Float(string="Monthly Rent", help="Monthly Rental Income")
    instal = fields.Integer(string="Installments", help="Number of Payments")
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    is_terminated = fields.Boolean("Terminated", default=False)

    _sql_constraints = [('date_from', 'date_to', 'Date From-To must be unique per Contract...!'), ]


##############################################################################################################
class PropertyContUnit(models.Model):
    _name = 'property.cont.unit'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Contract Unit"

    hide_terminate = fields.Boolean('Hide', default=False, compute='_compute_lines')
    is_terminated = fields.Boolean("Is Terminated", default=False)

    @api.depends('unit_id')
    def _compute_lines(self):
        for rec in self:
            rec.hide_terminate = True if len(self) > 1 else False

    def leapyr(self, ds, de):
        year_ds = int(ds[:4])
        year_de = int(de[:4])
        no_of_years = (year_de - year_ds) + 1
        leap_years = []
        for year in range(0, no_of_years):
            n = year + int(ds[:4])
            if n % 4 == 0 and n % 100 != 0:
                leap_years.append(n)
            elif n % 400 == 0:
                leap_years.append(n)

        return len(list((tuple(leap_years))))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('property.cont.unit') or 'New'
        return super(PropertyContUnit, self).create(vals_list)

    def get_months_between_dates(self, d1, d2):
        from datetime import datetime
        d1 = datetime.strptime(str(d1)[:10], "%Y-%m-%d")
        d2 = datetime.strptime(str(d2)[:10], "%Y-%m-%d")
        val = float(abs((d2 - d1).days) + 1) / float(30)
        val = int(round(val))
        return val

    def od_get_no_of_years(self, ds, dt):
        from datetime import datetime
        d1 = datetime.strptime(str(ds)[:10], "%Y-%m-%d")
        d2 = datetime.strptime(str(dt)[:10], "%Y-%m-%d")
        days = abs((d2 - d1).days) + 1

        if days <= 366:
            return 1
        elif days > 366 and days <= 740:
            return 2
        elif days > 740 and days <= 1100:
            return 3
        elif days > 1100 and days <= 1480:
            return 4
        else:
            return 5

    def od_diff_month(self, d1, d2):
        from datetime import datetime
        return (d1.year - d2.year) * 12 + d1.month - d2.month

    def get_months_between_dates(self, d1, d2):
        from datetime import datetime
        d1 = datetime.strptime(str(d1)[:10], "%Y-%m-%d")
        d2 = datetime.strptime(str(d2)[:10], "%Y-%m-%d")
        val = float(abs((d2 - d1).days) + 1) / float(30)
        val = int(round(val))
        return val

    @api.onchange('unit_id')
    def onchange_unit(self):
        if self.unit_id.floor_id:
            self.floor_id = self.unit_id.floor_id
        if self.unit_id.net_area:
            self.net_area = self.unit_id.net_area
        if self.unit_id.monthly_rent:
            self.list_rent = self.unit_id.monthly_rent
        if self.unit_id.gross_area:
            self.gross_area = self.unit_id.gross_area
        unit_id = self.unit_id
        date_start = self.cont_id.date_start
        date_stop = self.cont_id.date_stop
        cont_id = self.cont_id.id
        contract_line_obj = self.env['property.cont.unit']
        contract_line = contract_line_obj.search([('unit_id', '=', unit_id.id), ('cont_id', '!=', cont_id)])
        if len(contract_line) > 0:
            for unit in contract_line:
                unit.list_rent = unit_id.monthly_rent
                start_dt = unit.cont_id and unit.cont_id.date_stop
                end_dt = unit.cont_id and unit.cont_id.date_stop
                if start_dt <= date_start and end_dt >= date_stop:
                    self.is_avail = 'occup'
                elif start_dt >= date_start and start_dt <= date_stop:
                    self.is_avail = 'occup'
                elif end_dt >= date_start and end_dt <= date_stop:
                    self.is_avail = 'occup'
                else:
                    self.is_avail = 'avail'
        else:
            self.is_avail = 'avail'

    def terminate_unit(self):
        collection_total = sum(self.cont_id.payment_line.filtered(lambda pl: pl.kg_state != 'posted').mapped('amount'))
        collection_lines = len(self.cont_id.payment_line.filtered(lambda pl: pl.kg_state != 'posted'))
        revenue_total = sum(self.cont_id.account_line.filtered(lambda al: al.kg_state != 'posted').mapped('revenue'))
        df_revenue_total = sum(
            self.cont_id.account_line.filtered(lambda al: al.kg_state != 'posted').mapped('deffered_revenue'))
        revenue_lines = len(self.cont_id.account_line.filtered(lambda al: al.kg_state != 'posted'))
        for rec in self.cont_id:
            rec.payment_line.filtered(lambda pl: pl.kg_state != 'posted').unlink()
            rec.account_line.filtered(lambda al: al.kg_state != 'posted').unlink()
            # rec.rent_line.search([('rent', '=', self.unit_rent)]).is_terminated = True
            self.unit_rent = 0
            rec.generate_rent_lines()
            rec.acc_lines()
            # rec.validate()
        self.is_terminated = True

    name = fields.Char(string="Name")
    unit_id = fields.Many2one('property.unit', string="Unit", required=True)
    net_area = fields.Float(string="Net Area", tracking=True)
    gross_area = fields.Float(string="Gross Area", tracking=True)
    unit_sqft = fields.Float(string="Rent/SQFT", tracking=True)
    list_rent = fields.Float(string="Unit Rent", tracking=True, store=True)
    duration = fields.Selection([('mt', 'Monthly'), ('yr', 'Yearly')], string='Period', index=True, required=True,
                                default='mt')
    year_rent = fields.Float(string="Total Rent", tracking=True)
    unit_rent = fields.Float(string="Rent Due", required=True, tracking=True)
    free_unit_mth = fields.Integer(string="Free Days", help="Free Period")
    line_disc = fields.Float(string="Disc", tracking=True)
    mth_count = fields.Integer(string="Days", help="Rental Period")
    auto_line = fields.Boolean(string="Base Rent")
    is_avail = fields.Selection([('avail', 'Available'), ('occup', 'Occupied')], string="Available")
    percent = fields.Float(string="Renew Percent")
    unit_from = fields.Date(string="Date From", required=True, tracking=True, related='cont_id.date_start')
    unit_to = fields.Date(string="Date To", required=True, tracking=True, related='cont_id.date_stop')
    date_from = fields.Date(string="Contract Date From", tracking=True)
    date_to = fields.Date(string="Contract Date To", tracking=True)
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True)
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    build_id = fields.Many2one('property.master', string="Property", related='cont_id.build_id')
    floor_id = fields.Many2one('property.floor', string="Floor")
    floor_name_id = fields.Many2one('floor.master', string="Floor Name")
    tax_ids = fields.Many2many('account.tax', string="Taxes", domain="[('type_tax_use', '=', 'sale')]")
    tax_amount = fields.Float("Tax Amount", compute="_compute_amount")
    # sub_total = fields.Float("Subtotal", compute="compute_tax_amount")
    unit_market_value = fields.Float(related='unit_id.monthly_rent', string='Market Value')
    # unit_annual = fields.Float(related='unit_id.annual_rent')
    untaxed_rent = fields.Float()

    _sql_constraints = [('unit_id', 'cont_id', 'Unit must be unique per Contract...!'), ]

    def _convert_to_tax_base_line_dict(self):
        """ Convert the current record to a dictionary in order to use the generic taxes computation method
        defined on account.tax.

        :return: A python dictionary.
        """
        self.ensure_one()
        # for rec in self:
        # rec.year_rent
        yr_rent = 0

        if self.unit_from and self.unit_to:
            d1 = self.unit_from
            d2 = self.unit_to
            free = self.free_unit_mth

            d3 = d1 + timedelta(days=free)
            no_of_leapyear = self.leapyr(str(d1), str(d2))
            tdays = (d2 - d1).days
            tdays = tdays + 1
            rdays = (d2 - d3).days
            no_of_months = self.get_months_between_dates(d2, d3)
            no_of_years = self.od_get_no_of_years(str(d2), str(d3))
            date_diff = (d2 - d1).days
            # year_rent = rec.list_rent
            if self.unit_sqft > 0:
                if self.duration == 'yr':
                    yr_rent = self.unit_sqft * self.net_area * no_of_years
                else:
                    yr_rent = (self.unit_sqft * self.net_area) * no_of_months
            if self.list_rent > 0:
                if self.duration == 'yr':
                    yr_rent = self.list_rent * no_of_years
                else:
                    if date_diff < 30:
                        print("AAAAAAAAAAAA11111111111")
                        if d2.month == d1.month:
                            total_days_in_month = calendar.monthrange(d1.year, d1.month)[1]
                            day_list_rent = self.list_rent / total_days_in_month
                            yr_rent = day_list_rent * (date_diff + 1)
                        else:
                            total_days_frst_month = calendar.monthrange(d1.year, d1.month)[1]
                            per_day_rent_frst_mnth = self.list_rent / total_days_frst_month
                            nmbr_day_frst_mnth = calendar.monthrange(d1.year, d1.month)[1] - d1.day
                            yr_rent_frst_mnth = per_day_rent_frst_mnth * (nmbr_day_frst_mnth + 1)
                            total_days_scnd_month = calendar.monthrange(d2.year, d2.month)[1]
                            per_day_rent_scnd_mnth = self.list_rent / total_days_scnd_month
                            nmbr_day_scnd_mnth = d2.day
                            yr_rent_scnd_mnth = per_day_rent_scnd_mnth * nmbr_day_scnd_mnth
                            yr_rent = yr_rent_frst_mnth + yr_rent_scnd_mnth
                    else:
                        yr_rent = self.list_rent * no_of_months

            return self.env['account.tax']._convert_to_tax_base_line_dict(
                self,
                # partner=self.order_id.partner_id,
                currency=self.env.company.currency_id,
                # product=self.product_id,
                taxes=self.tax_ids,
                price_unit=yr_rent,
                quantity=1,
                discount=self.line_disc,
                # price_subtotal=self.price_subtotal,
            )

    @api.onchange('unit_from', 'unit_to')
    def onchange_dates(self):
        if not self.unit_from and not self.unit_to:
            raise ValidationError('Add the Contract Start Date and Contract End Date')

    @api.depends('list_rent', 'line_disc', 'tax_ids', 'tax_amount', 'year_rent')
    def _compute_amount(self):
        """
        Compute the amounts of the Unit line.
        """

        for line in self:
            line.tax_amount = False
            if line.unit_from and line.unit_to:
                tax_results = self.env['account.tax']._compute_taxes([line._convert_to_tax_base_line_dict()])
                totals = list(tax_results['totals'].values())[0]
                amount_untaxed = totals['amount_untaxed']
                amount_tax = totals['amount_tax']
                line.update({
                    'untaxed_rent': amount_untaxed,
                    'tax_amount': amount_tax,
                    'year_rent': amount_untaxed + amount_tax,
                    'unit_rent': amount_untaxed + amount_tax,
                })

    # @api.depends('tax_ids')
    # def _compute_year_rent(self):
    #     for record in self:
    #         year_rent = record.list_rent
    #         for tax in record.tax_ids:
    #             if tax.price_include == False:
    #                 year_rent += (year_rent * tax.amount / 100)
    #         record.year_rent = year_rent
    #         record.unit_rent = record.year_rent - record.line_disc

    @api.onchange('unit_id')
    def unit_onchange(self):
        dt_from = self.cont_id.date_start
        dt_to = self.cont_id.date_stop
        if self.unit_id and not self.unit_from:
            self.unit_from = dt_from
            self.unit_to = dt_to
        rent_lines = self.unit_id.rent_line
        if len(rent_lines) > 0 and self.unit_id:
            line_ids = rent_lines.search(
                [('date_from', '<=', dt_from), ('date_to', '>=', dt_from), ('unit_id', '=', self.unit_id.id)])
            for line in line_ids:
                self.unit_sqft = line.sqft
                list_rent = line.rent
                sqft_rent = line.sqft
                duration = line.duration

    @api.onchange('unit_from', 'unit_to')
    def unit_start_onchange(self):
        if self.unit_from and self.unit_to:
            dt_from = self.unit_from
            dt_to = self.unit_to
            mth_count = (dt_to - dt_from).days
            self.mth_count = mth_count + 1

    @api.onchange('unit_id', 'unit_from', 'unit_to', 'year_rent', 'percent', 'mth_count', 'free_unit_mth', 'unit_sqft',
                  'net_area', 'list_rent', 'duration')
    def onchange_unit_values(self):
        if self.unit_from and self.unit_to:
            d1 = self.unit_from
            d2 = self.unit_to
            free = self.free_unit_mth

            d3 = d1 + timedelta(days=free)
            no_of_leapyear = self.leapyr(str(d1), str(d2))
            tdays = (d2 - d1).days
            tdays = tdays + 1
            rdays = (d2 - d3).days
            no_of_months = self.get_months_between_dates(d2, d3)
            no_of_years = self.od_get_no_of_years(str(d2), str(d3))
            date_obj = datetime.strptime(str(self.cont_id.date_start), '%Y-%m-%d')
            date_end_obj = datetime.strptime(str(self.cont_id.date_stop), '%Y-%m-%d')
            difference = relativedelta(date_end_obj, date_obj).days
            rdays = ((rdays + 1) - no_of_leapyear)
            yr_rent = 0
            if self.duration == 'yr' and no_of_months < 12:
                self.duration = False
                raise ValidationError("The date difference does not allow a yearly contract")
            if self.unit_sqft > 0:
                if self.duration == 'yr':
                    yr_rent = self.unit_sqft * self.net_area * no_of_years
                else:
                    yr_rent = (self.unit_sqft * self.net_area) * no_of_months
            if self.list_rent > 0:
                if self.duration == 'yr':
                    yr_rent = self.list_rent * no_of_years
                else:
                    if difference < 30:

                        if date_end_obj.month == date_obj.month:
                            total_days_in_month = calendar.monthrange(date_obj.year, date_obj.month)[1]
                            day_list_rent = self.list_rent / total_days_in_month
                            yr_rent = day_list_rent * (difference)
                        else:
                            total_days_frst_month = calendar.monthrange(date_obj.year, date_obj.month)[1]
                            per_day_rent_frst_mnth = self.list_rent / total_days_frst_month
                            nmbr_day_frst_mnth = calendar.monthrange(date_obj.year, date_obj.month)[1] - date_obj.day
                            yr_rent_frst_mnth = per_day_rent_frst_mnth * nmbr_day_frst_mnth
                            total_days_scnd_month = calendar.monthrange(date_end_obj.year, date_end_obj.month)[1]
                            per_day_rent_scnd_mnth = self.list_rent / total_days_scnd_month
                            nmbr_day_scnd_mnth = calendar.monthrange(date_end_obj.year, date_end_obj.month)[
                                                     1] - date_end_obj.day
                            yr_rent_scnd_mnth = per_day_rent_scnd_mnth * nmbr_day_scnd_mnth
                            yr_rent = yr_rent_frst_mnth + yr_rent_scnd_mnth

                    else:
                        yr_rent = self.list_rent * no_of_months
            conval = yr_rent
            if self.percent > 0:
                yr_rent = yr_rent + ((yr_rent * self.percent) / 100)
            self.year_rent = yr_rent
            self.unit_rent = yr_rent - self.line_disc


# Contract Payments
class PropertyContPayment(models.Model):
    _name = 'property.cont.payment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Contract Payment"
    _order = "type asc,date"

    ##################################################################
    available_payment_method_line_ids = fields.Many2many('account.payment.method.line',
                                                         compute='_compute_payment_method_line_fields')
    payment_method_line_id = fields.Many2one('account.payment.method.line', string='Payment Method',
                                             readonly=False, store=True,
                                             compute='_compute_payment_method_line_id',
                                             domain="[('id', 'in', available_payment_method_line_ids)]")

    @api.depends('journal_id')
    def _compute_payment_method_line_id(self):
        ''' Compute the 'payment_method_line_id' field.
        This field is not computed in '_compute_payment_method_fields' because it's a stored editable one.
        '''
        for pay in self:
            available_payment_method_lines = pay.journal_id._get_available_payment_method_lines('inbound')
            if pay.payment_method_line_id in available_payment_method_lines:
                pay.payment_method_line_id = pay.payment_method_line_id
            elif available_payment_method_lines:
                pay.payment_method_line_id = available_payment_method_lines[0]._origin
            else:
                pay.payment_method_line_id = False

    @api.depends('journal_id')
    def _compute_payment_method_line_fields(self):
        for pay in self:
            pay.available_payment_method_line_ids = pay.journal_id._get_available_payment_method_lines('inbound')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            cont_id = vals.get('cont_id')
            cont_obj = self.env['property.contract'].browse(cont_id)
            build_id = cont_obj.build_id and cont_obj.build_id.id
            vals['property_id'] = build_id
        return super(PropertyContPayment, self).create(vals_list)

    def replace_cheque_entry(self):
        active_ids = self._context.get('active_id')
        cheque_obj = self
        if cheque_obj.replaced_move_id:
            raise ValidationError("entry already generated")

        journal_id = cheque_obj.journal_id and cheque_obj.journal_id.id
        old_name = cheque_obj.name + '(replaced)'

        new_name = cheque_obj.name
        date = cheque_obj.date
        deposit = cheque_obj.deposit
        amount = cheque_obj.amount
        cont_id = cheque_obj.cont_id and cheque_obj.cont_id.id
        submit = cheque_obj.submit
        analytic_id = cheque_obj.cont_id.analytic_id and cheque_obj.cont_id.analytic_id.id
        # cost_center = cheque_obj.cont_id.build_id and cheque_obj.cont_id.build_id.orchid_cc_id and cheque_obj.cont_id.build_id.orchid_cc_id.id
        old_lines = []
        partner_id = cheque_obj.partner_id and cheque_obj.partner_id.id
        cheque_obj.name = old_name
        recivable_acc_id = cheque_obj.partner_id.property_account_receivable_id.id
        #    	self.env['property.cont.payment'].create({'journal_id':journal_id,'name':'0000','date':date,'deposit':deposit,'amount':amount,'cont_id':cont_id,'submit':submit,'partner_id':partner_id})
        # removed ''orchid_cc_id':cost_center'
        od_debit = (0, 0, {'account_id': recivable_acc_id, 'partner_id': partner_id,
                           'name': old_name, 'credit': 0.0, 'debit': amount})
        # removed ''orchid_cc_id':cost_center'
        od_credit = (0, 0,
                     {'account_id': recivable_acc_id, 'partner_id': partner_id,
                      'name': old_name, 'credit': amount, 'debit': 0.0})

        old_lines.append(od_credit)
        old_lines.append(od_debit)
        analytic_obj = cheque_obj.agree_id.analytic_id

        result = self.env['account.move'].create(
            {'journal_id': journal_id, 'ref': cheque_obj.cont_id.name, 'line_ids': old_lines})
        cheque_obj.replaced_move_id = result.id
        result.action_post()

    #    	return True

    def od_replace_cheque(self):
        if len(self._context.get('active_ids', [])) > 1:
            raise ValidationError("you cannot select two record at a time")
        domain = []
        action = self.env.ref('property_management.action_replace_check_wiz')
        result = action.read()[0]
        ctx = dict()
        value = self.env['property.cont.payment'].browse(self._context.get('active_ids', [])[0]).amount
        if self.env['property.cont.payment'].browse(self._context.get('active_ids', [])[0]).kg_state == 'replaced':
            raise ValidationError("already replaced")

        ctx.update({
            'default_payment_id': self._context.get('active_ids', [])[0],
            'default_cheque_value': value
        })

        result['context'] = ctx
        return result

    def send_notification(self):
        date_now = date.today()
        match = self.search([])
        for i in match:
            if i.date:
                exp_date = i.date - timedelta(days=10)
                if date_now == exp_date:
                    template_id = self.env.ref('property_management.notify_check_released_email')
                    template_id.send_mail(i.id, force_send=True)

    @api.depends('cont_id')
    def _get_state(self):
        for rec in self:
            state = rec.cont_id.state
            rec.state = state

    @api.depends('cont_id', 'name')
    def _get_partner(self):
        for rec in self:
            cont_id = rec.cont_id
            rec.partner_id = False
            if cont_id:
                rec.partner_id = rec.cont_id.customer_id.id or False

    name = fields.Char(string="Number", required=True)
    replaced_move_id = fields.Many2one('account.move', string='Replaced Entry')
    date = fields.Date(string="Date", required=True)
    journal_id = fields.Many2one('account.journal', string='Journal', required=True)
    deposit = fields.Float(string="Deposit", required=True)
    amount = fields.Float(string="Amount", required=True)
    cust_bank_id = fields.Many2one('property.bank', string="Issue Bank")
    ref = fields.Char(string="Reference")
    submit = fields.Selection([('hand', 'In Hand'), ('bank', 'Deposited')], string="Submit", default='hand')
    move_id = fields.Many2one('account.move', string="Journal", tracking=True)
    payment_id = fields.Many2one('account.payment', string="Payment", tracking=True)
    ret_date = fields.Date(string="Ret. Date")
    ret_charge = fields.Float(string="Charge")
    rev_move_id = fields.Many2one('account.move', string="Retn. JV", tracking=True)
    sub_date = fields.Date(string="Sub.Date")
    type = fields.Selection([
        ('deposit', 'Deposit'),
        ('payment', 'Payment'),
        ('commission_paid', 'Commission Paid'),
        ('commission_received', 'Commission Received'),
        ('settlement', 'Settlement'),
        ('expense', 'Expense'),
        ('income', 'Income'),
    ], string='Status', default='payment')
    sub_move_id = fields.Many2one('account.move', string="ReSub. JV", tracking=True)
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True, store=True,
                                 compute="_get_partner")
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    state = fields.Char(string='State', store=True, compute="_get_state")
    property_id = fields.Many2one('property.master', string='Property')

    kg_state = fields.Selection([
        ('draft', 'Draft'),
        ('cancel', 'Cancel'),
        ('posted', 'Posted'),
        ('replaced', 'Replaced'),
    ], string='Status', default='draft')

    # Bank Deposit Flag

    def bank_deposit(self):
        self.write({'submit': 'bank'})

    def payment_account_move(self):
        # cost_center = self.cont_id and self.cont_id.build_id and self.cont_id.build_id.orchid_cc_id and self.cont_id.build_id.orchid_cc_id.id
        if self.type != 'settlement':
            if self.cont_id.state == 'cancel':
                raise ValidationError("Contract terminated already")

        if self.type == 'commission_paid':
            if self.move_id and self.move_id.id:
                raise ValidationError("already posted")
            line_vals = []
            agent_payable_acc_id = self.cont_id.agent_id and self.cont_id.agent_id.property_account_payable_id and self.cont_id.agent_id.property_account_payable_id.id
            cust_bank_id = self.journal_id and self.journal_id.default_account_id.id
            part_id = self.cont_id.agent_id and self.cont_id.agent_id.id
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            name = self.name
            if not cust_bank_id:
                raise ValidationError("no account defined inside the journal")
            if not agent_payable_acc_id:
                raise ValidationError("agent or agent payable account not defined")
            # amount = self.amount
            # date = self.date
            # move_vals = {'journal_id': self.journal_id and self.journal_id.id, 'date': date,
            #              'ref': str(self.cont_id.name) + name}
            # # removed ''orchid_cc_id':cost_center'
            # line1 = (0, 0, {'account_id': agent_payable_acc_id, 'partner_id': part_id, 'name': name, 'credit': 0,
            #                 'debit': amount})
            # # removed ''orchid_cc_id':cost_center'
            # line2 = (0, 0,
            #          {'account_id': cust_bank_id, 'partner_id': part_id, 'name': name, 'credit': amount, 'debit': 0})
            # line_vals.append(line1)
            # line_vals.append(line2)
            # move_vals['line_ids'] = line_vals
            # move_pool = self.env['account.move']
            # move = move_pool.create(move_vals)
            # move.action_post
            # self.move_id = move.id

            payment_data = {
                # 'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'partner_id': self.cont_id.customer_id.id,
                'amount': self.amount,
                'journal_id': self.journal_id.id,
                'date': self.date,
                'ref': str(self.cont_id.name) + name,
                'payment_method_line_id': self.payment_method_line_id.id,
                'property_contract_id': self.cont_id.id

                # 'check_advance_payment': True
            }
            payment = self.env['account.payment']
            payment_data = payment.create(payment_data)
            payment_data.action_post()
            self.payment_id = payment_data.id
        elif self.type == 'commission_received':
            if self.move_id and self.move_id.id:
                raise ValidationError("already posted")
            line_vals = []
            cust_rec_acc_id = self.cont_id.customer_id and self.cont_id.customer_id.property_account_receivable_id and self.cont_id.customer_id.property_account_receivable_id.id
            cust_bank_id = self.journal_id and self.journal_id.default_account_id.id
            part_id = self.cont_id.customer_id and self.cont_id.customer_id.id
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            name = self.name
            if not cust_bank_id:
                raise ValidationError("no account defined inside the journal")
            if not cust_rec_acc_id:
                raise ValidationError("customer or customer receivable account not defined")
            # amount = self.amount
            # date = self.date
            # move_vals = {'journal_id': self.journal_id and self.journal_id.id, 'date': date,
            #              'ref': str(self.cont_id.name) + name}
            # # removed ''orchid_cc_id':cost_center'
            # line1 = (0, 0,
            #          {'account_id': cust_rec_acc_id, 'partner_id': part_id, 'name': name, 'credit': amount, 'debit': 0})
            # # removed ''orchid_cc_id':cost_center'
            # line2 = (0, 0,
            #          {'account_id': cust_bank_id, 'partner_id': part_id, 'name': name, 'credit': 0, 'debit': amount})
            # line_vals.append(line1)
            # line_vals.append(line2)
            # move_vals['line_ids'] = line_vals
            # move_pool = self.env['account.move']
            # move = move_pool.create(move_vals)
            # move.action_post
            # self.move_id = move.id
            payment_data = {
                # 'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'partner_id': self.cont_id.customer_id.id,
                'amount': self.amount,
                'journal_id': self.journal_id.id,
                'date': self.date,
                'ref': str(self.cont_id.name) + name,
                'payment_method_line_id': self.payment_method_line_id.id,
                'property_contract_id': self.cont_id.id

                # 'check_advance_payment': True
            }
            payment = self.env['account.payment']
            # payment.create(payment_data)
            payment_data = payment.create(payment_data)
            payment_data.action_post()
            self.payment_id = payment_data.id

        elif self.type == 'settlement':
            if self.move_id and self.move_id.id:
                raise ValidationError("already posted")
            debit_acc_id = False
            credit_acc_id = False
            line_vals = []

            cust_rec_acc_id = self.cont_id.customer_id and self.cont_id.customer_id.property_account_receivable_id and self.cont_id.customer_id.property_account_receivable_id.id
            cust_bank_id = self.journal_id and self.journal_id.default_account_id.id
            part_id = self.cont_id.customer_id and self.cont_id.customer_id.id
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            name = self.name

            if not cust_bank_id:
                raise ValidationError("no account defined inside the journal")
            if not cust_rec_acc_id:
                raise ValidationError("customer or customer receivable account not defined")
            if self.amount < 0:
                credit_acc_id = cust_bank_id
                debit_acc_id = cust_rec_acc_id
            else:
                credit_acc_id = cust_rec_acc_id
                debit_acc_id = cust_bank_id

            # amount = self.amount
            # date = self.date
            # move_vals = {'journal_id': self.journal_id and self.journal_id.id, 'date': date,
            #              'ref': str(self.cont_id.name) + name}
            # line1 = ()
            # line2 = ()
            #
            # if amount > 0:
            #     # removed ''orchid_cc_id':cost_center'
            #     line1 = (0, 0, {'account_id': credit_acc_id, 'partner_id': part_id,
            #                     'name': name, 'credit': amount, 'debit': 0})
            #     # removed ''orchid_cc_id':cost_center'
            #     line2 = (0, 0, {'account_id': debit_acc_id, 'partner_id': part_id,
            #                     'name': name, 'credit': 0, 'debit': amount})
            # else:
            #     # removed ''orchid_cc_id':cost_center'
            #     line1 = (0, 0, {'account_id': credit_acc_id, 'partner_id': part_id,
            #                     'name': name, 'credit': abs(amount), 'debit': 0})
            #     # removed ''orchid_cc_id':cost_center'
            #     line2 = (0, 0, {'account_id': debit_acc_id, 'partner_id': part_id,
            #                     'name': name, 'credit': 0, 'debit': abs(amount)})
            # line_vals.append(line1)
            # line_vals.append(line2)
            # move_vals['line_ids'] = line_vals
            # move_pool = self.env['account.move']
            # move = move_pool.create(move_vals)
            # move.action_post
            # self.move_id = move.id
            payment_data = {
                # 'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'partner_id': self.cont_id.customer_id.id,
                'amount': self.amount,
                'journal_id': self.journal_id.id,
                'date': self.date,
                'ref': str(self.cont_id.name) + name,
                'payment_method_line_id': self.payment_method_line_id.id,
                'property_contract_id': self.cont_id.id

                # 'check_advance_payment': True
            }
            payment = self.env['account.payment']
            # payment.create(payment_data)
            payment_data = payment.create(payment_data)
            payment_data.action_post()
            self.payment_id = payment_data.id
        else:
            # deposit_account_id = self.env['ir.default'].get('res.config.settings',
            #                                                        'deposit_account_id')
            deposit_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.deposit_account_id'))).id
            # advance_account_id = self.env['ir.default'].get('res.config.settings',
            #                                                        'advance_account_id')
            advance_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.advance_account_id'))).id
            # cheque_account_id = self.env['ir.default'].get('res.config.settings',
            #                                                       'cheque_account_id')
            cheque_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.cheque_account_id'))).id
            journal_id = self.journal_id.id
            partner_id = self.cont_id.customer_id and self.cont_id.customer_id.id or False
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            journal_account_id = False
            if journal_id:
                journal = self.env['account.journal'].browse(journal_id)
                journal_account_id = journal.default_account_id.id

                '''# change default account id'''

            partner_account_id = False
            if partner_id:
                partner = self.env['res.partner'].browse(partner_id)
                partner_account_id = partner.property_account_receivable_id.id
            payment_data = {
                # 'currency_id': self.currency_id.id,
                'payment_type': 'inbound',
                'partner_type': 'customer',
                'partner_id': self.cont_id.customer_id.id,
                'amount': self.amount,
                'journal_id': self.journal_id.id,
                'date': self.date,
                'ref': str(self.cont_id.name) + self.name,
                'payment_method_line_id': self.payment_method_line_id.id,
                'property_contract_id': self.cont_id.id
                # 'check_advance_payment': True
            }
            payment = self.env['account.payment']
            # payment.create(payment_data)
            payment_data = payment.create(payment_data)
            payment_data.action_post()
            self.payment_id = payment_data.id

            # name = self.name
            # amount = self.amount
            #
            # deposit = self.deposit
            # total = amount
            #
            # if deposit > 0:
            #     total = amount + deposit
            #
            # date = self.date
            # move_vals = {'journal_id': journal_id, 'date': date, 'ref': str(self.cont_id.name) + name}
            # move_line = []

            # if amount > 0 or deposit > 0:
            #     if journal_account_id and cheque_account_id and advance_account_id and partner_account_id:
            #         # removed ''orchid_cc_id':cost_center'
            #         cheque_account_id = (0, 0, {'account_id': cheque_account_id, 'partner_id': partner_id,
            #                                     'name': name, 'credit': total,
            #                                     'debit': 0.0})
            #         # removed ''orchid_cc_id':cost_center'
            #         bank_line_vals = (0, 0, {'account_id': journal_account_id, 'partner_id': partner_id,
            #                                  'name': name, 'credit': 0.0,
            #                                  'debit': total})
            #         # removed ''orchid_cc_id':cost_center'
            #         advance_line_vals = (0, 0, {'account_id': advance_account_id, 'partner_id': partner_id,
            #                                     'name': name, 'credit': 0.0,
            #                                     'debit': amount})
            #         # removed ''orchid_cc_id':cost_center'
            #         customer_line_vals = (0, 0, {'account_id': partner_account_id, 'partner_id': partner_id,
            #                                      'name': name, 'credit': amount,
            #                                      'debit': 0.0})
            #         move_line.append(cheque_account_id)
            #         move_line.append(bank_line_vals)
            #         move_line.append(advance_line_vals)
            #         move_line.append(customer_line_vals)
            #         move_vals['line_ids'] = move_line
            #         move_pool = self.env['account.move']
            #         move = move_pool.create(move_vals)
            #         move.action_post()
            #         if self.move_id:
            #             self.write({'sub_move_id': move.id, 'rev_move_id': False, 'ret_date': False, 'submit': 'bank'})
            #         else:
            #             self.write({'move_id': move.id, 'submit': 'bank'})
            #     else:
            #         raise ValidationError("Account/Jounral not set !!!!")

        self.kg_state = 'posted'

    def payment_move(self):
        if self.cont_id.state in ('draft', 'post', 'renew'):
            raise ValidationError('Contract not Confirmed !!!!')
        elif self.move_id:
            raise ValidationError("Posted Journal Exist !!!!")
        else:
            self.payment_account_move()

    def submit_payment_move(self):
        if not self.sub_date:
            raise ValidationError("Re Submit Date not set !!!!")
        elif self.sub_move_id:
            raise ValidationError("Reversal Journal Exist !!!!")
        elif not self.rev_move_id:
            raise ValidationError("Return Journal Doesn't Exist !!!!")
        elif self.sub_date < self.date:
            raise ValidationError("Re Submit Date should be Greater than Post Date")
        elif self.ret_date and self.sub_date < self.ret_date:
            raise ValidationError("Resubmit Date should be Greater than Return Date")
        else:
            self.payment_account_move()

    def reverse_payment_move(self):
        # cost_center = self.cont_id and self.cont_id.build_id and self.cont_id.build_id.orchid_cc_id and self.cont_id.build_id.orchid_cc_id.id
        if not self.ret_date:
            raise ValidationError("Return Date not set")
        elif self.rev_move_id:
            raise ValidationError("Reversal Journal Exist")
        elif not self.move_id:
            raise ValidationError("Posted Journal Doesn't Exit")
        elif self.ret_date < self.date:
            raise ValidationError("Return Date should be Greater than Post Date")
        elif self.sub_date and self.ret_date < self.sub_date:
            raise ValidationError("Return Date should be Greater than Resubmit Date")
        else:
            if self.sub_move_id:
                ac_move_id = self.sub_move_id
            else:
                ac_move_id = self.move_id
            date = self.ret_date or fields.Date.today()
            # bounce_journal_id = self.env['ir.default'].get('res.config.settings',
            #                                                       'bounce_journal_id')
            bounce_journal_id = self.env['account.journal'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.bounce_journal_id'))).id
            journal_id = bounce_journal_id or ac_move_id.journal_id.id,
            # bounce_account_id = self.env['ir.default'].get('res.config.settings',
            #                                                       'bounce_account_id')
            bounce_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.bounce_account_id'))).id

            partner_id = self.cont_id.customer_id and self.cont_id.customer_id.id or False
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            partner_account_id = False
            if partner_id:
                partner = self.env['res.partner'].browse(partner_id)
                partner_account_id = partner.property_account_receivable_id.id
            acmove_line = self.env['account.move.line']
            line_ids = acmove_line.search([('move_id', '=', ac_move_id.id)])
            move_vals = {'journal_id': journal_id, 'date': date, 'ref': _('reversal of: ') + ac_move_id.name}
            ret_charge = self.ret_charge
            move_line = []
            if journal_id and bounce_account_id:
                for acm_line in line_ids:
                    line_vals = (0, 0, {'account_id': acm_line.account_id.id, 'partner_id': partner_id,
                                        'name': _('reversal of: ') + acm_line.name,
                                        'credit': acm_line.debit, 'debit': acm_line.credit,
                                        'amount_currency': -acm_line.amount_currency})
                    move_line.append(line_vals)
                if ret_charge > 0:
                    # removed ''orchid_cc_id':cost_center'
                    charge_line_vals = (0, 0, {'account_id': bounce_account_id, 'partner_id': partner_id,
                                               'name': _('return charges of: ') + acm_line.name, 'credit': ret_charge,
                                               'debit': 0.0})
                    # removed ''orchid_cc_id':cost_center'
                    tenant_line_vals = (0, 0, {'account_id': partner_account_id, 'partner_id': partner_id,
                                               'name': _('return charges of: ') + acm_line.name, 'credit': 0.0,
                                               'debit': ret_charge})
                    move_line.append(charge_line_vals)
                    move_line.append(tenant_line_vals)
                move_vals['line_ids'] = move_line
                move_pool = self.env['account.move']
                move = move_pool.create(move_vals)
                move.action_post()
                self.write({'rev_move_id': move.id, 'sub_move_id': False, 'sub_date': False})

                # payment_user_id = self.env['ir.default'].get('res.config.settings', 'task_user_id')
                payment_user_id = self.env['res.users'].browse(
                    int(self.env['ir.config_parameter'].sudo().get_param('property_management.task_user_id'))).id
                analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
                # project_id = self.env['project.project'].search([('analytic_account_id', '=', analytic_id)], limit=1)
                # task_pool = self.env['project.task']
                # task_val = {'name': self.cont_id.name + _(' - Cheque Return'), 'project_id': project_id.id,
                #             'user_ids': [payment_user_id], }
                # task = task_pool.create(task_val)
                template_id = self.env.ref('property_management.notify_check_return_email')
                template_id.send_mail(self.id, force_send=True)

            else:
                raise ValidationError("Account/Jounral not set !!!!")


# Contract Account

class PropertyContAccountdetail(models.Model):
    _name = 'property.cont.account.detail'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Contract Account Detail"
    _order = "unit_id,date asc"

    def dummy(self):
        for rec in self:
            return True

    @api.depends('cont_id', 'name')
    def _get_partner(self):
        for rec in self:
            cont_id = rec.cont_id
            rec.partner_id = False
            if cont_id:
                rec.partner_id = rec.cont_id.customer_id.id or False

    name = fields.Char(string="Month")
    date = fields.Date(string="Date", required=True)
    unit_id = fields.Many2one('property.unit', string="Unit")
    revenue = fields.Float(string="Income", required=True)
    deffered_revenue = fields.Float(string="De.Income")
    move_id = fields.Many2one('account.move', string="Journal", tracking=True)
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True, store=True,
                                 compute="_get_partner")
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    desc = fields.Char(string="Desc")
    tax_ids = fields.Many2many('account.tax')
    unit_ids = fields.Many2many('property.unit')
    rent_per_month = fields.Char(string="Rent",
                                 help="rent_per_month = The amount per day * Total number of remaining days in month")


class PropertyContAccount(models.Model):
    _name = 'property.cont.account'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Contract Account"
    _order = "date asc"

    def dummy(self):
        for rec in self:
            return True

    @api.depends('cont_id', 'name')
    def _get_partner(self):
        for rec in self:
            cont_id = rec.cont_id
            rec.partner_id = False
            if cont_id:
                rec.partner_id = rec.cont_id.customer_id.id or False

    name = fields.Char(string="Month")
    date = fields.Date(string="Date", required=True)
    revenue = fields.Float(string="Income", required=True)
    deffered_revenue = fields.Float(string="De.Income")
    move_id = fields.Many2one('account.move', string="Invoice", tracking=True)
    partner_id = fields.Many2one('res.partner', string="Customer", tracking=True, store=True,
                                 compute="_get_partner")
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    desc = fields.Char(string="Desc")
    kg_state = fields.Selection([
        ('draft', 'Draft'),
        ('cancel', 'Cancel'),
        ('posted', 'Posted'),
    ], string='Status', default='draft')
    tax_ids = fields.Many2many('account.tax')
    unit_id = fields.Many2many('property.unit')
    rent_per_month = fields.Char(string="Rent",
                                 help="rent_per_month = The amount per day * Total number of remaining days in month")

    # by ameen
    def get_month_end_day(self, date):
        date = datetime.strptime(str(date), '%Y-%m-%d')
        # last_date_of_month = datetime(date.year, date.month, 1) + relativedelta(months=1, days=-1)
        last_date_of_month = dateutil.parser.parse(
            str(datetime(date.year, date.month, 1) + relativedelta(months=1, days=-1))).date()
        return last_date_of_month

    def get_month_start_day(self, date):
        date = datetime.strptime(str(date), '%Y-%m-%d')
        first_day = dateutil.parser.parse(str(datetime(date.year, date.month, 1))).date()
        return first_day

    def get_month_day_range(self, date):
        date = datetime.strptime(str(date), '%Y-%m-%d')
        last_day = date + relativedelta(day=1, months=+1, days=-1)
        first_day = date + relativedelta(day=1)
        return first_day, last_day

    def revenue_move_post(self):
        for rec in self:
            rec.move_id.action_post()

    def revenue_move(self, rev=None):
        # cost_center = self.cont_id and self.cont_id.build_id and self.cont_id.build_id.orchid_cc_id and self.cont_id.build_id.orchid_cc_id.id
        if not self.deffered_revenue:
            raise ValidationError("You cannot Post it")

        if self.cont_id.state == 'cancel':
            raise ValidationError("Contract already terminated !!!!")

        if self.cont_id.state in ('draft', 'post', 'renew'):
            raise ValidationError("Contract not Confirmed !!!!")
        elif self.move_id:
            raise ValidationError("Invoice Exist !!!!")
        elif not self.unit_id.income_account_id:
            raise ValidationError("Please Add Income Account For Unit : %s " %self.unit_id.display_name)
        else:
            # revenue_journal_id = self.env['ir.default'].get('res.config.settings',
            #                                                        'revenue_journal_id')
            revenue_journal_id = self.env['account.journal'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.revenue_journal_id'))).id
            deffered_account_id = self.env['ir.default'].get('res.config.settings',
                                                             'deffered_account_id')
            deffered_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.deffered_account_id'))).id
            # revenue_account_id = self.cont_id and self.cont_id.con_type and self.cont_id.con_type.account_id and self.cont_id.con_type.account_id.id or \
            # self.env['ir.default'].get('res.config.settings',
            #                                   'revenue_account_id')
            revenue_account_id = self.cont_id and self.cont_id.con_type and self.cont_id.con_type.account_id and self.cont_id.con_type.account_id.id or \
                                 self.env['account.account'].browse(
                                     int(self.env['ir.config_parameter'].sudo().get_param(
                                         'property_management.revenue_account_id'))).id
            # advance_account_id = self.env['ir.default'].get('res.config.settings',
            #                                                        'advance_account_id')
            advance_account_id = self.env['account.account'].browse(
                int(self.env['ir.config_parameter'].sudo().get_param('property_management.advance_account_id'))).id

            journal_id = revenue_journal_id
            partner_id = self.cont_id.customer_id and self.cont_id.customer_id.id or False
            analytic_id = self.cont_id.analytic_id and self.cont_id.analytic_id.id or False
            partner_account_id = False
            if partner_id:
                partner = self.env['res.partner'].browse(partner_id)
                partner_account_id = partner.property_account_receivable_id.id
            name = self.name
            amount = self.revenue
            date = rev.date
            move_vals = {'partner_id': self.cont_id.customer_id.id,
                         'invoice_date_due': date, 'date': date, 'ref': str(self.cont_id.name) + name,
                         'move_type': 'out_invoice', 'property_contract_id': self.cont_id.id}
            move_line = []
            for prdct in self.cont_id.unit_line:
                analytic_distribution = {prdct.cont_id.analytic_id.id: 100}
                revenue = (rev.revenue * (prdct.list_rent / (sum(self.cont_id.unit_line.mapped('list_rent')))))
                line = (0, 0, {'product_id': prdct.unit_id.product_id.id, 'name': prdct.unit_id.product_id.name,
                               'quantity': 1, 'price_unit': revenue, 'tax_ids': [(6, 0, prdct.tax_ids.ids)],
                               'analytic_distribution': analytic_distribution,
                               'account_id': self.unit_id.income_account_id.id
                               })
                move_line.append(line)
            move_vals['invoice_line_ids'] = move_line
            move_pool = self.env['account.move']
            move = move_pool.create(move_vals)
            self.move_id = move.id
            # print(self.move_id.mapped('line_ids.account_id.name'),"dddwwwwssszzzzzzzzz")
            # print(self.unit_id.income_account_id.name, "eeeeeeeeeeee")

            # if revenue_journal_id and deffered_account_id and revenue_account_id and advance_account_id:
            #
            #     m_start_date = str(self.get_month_start_day(date))
            #     m_end_date = str(self.get_month_end_day(date))
            #     details_line_ids = self.env['property.cont.account.detail'].search(
            #         [('cont_id', '=', self.cont_id.id), ('date', '>=', m_start_date), ('date', '<=', m_end_date)])
            #     tot_revenue = 0
            #     for d_line in details_line_ids:
            #         product_id = d_line.unit_id and d_line.unit_id.product_id and d_line.unit_id.product_id.id or False
            #         # removed ''orchid_cc_id':cost_center'
            #         revenue_line_vals = (
            #             0, 0, {'account_id': revenue_account_id, 'partner_id': partner_id, 'name': name,
            #                    'credit': round(d_line.deffered_revenue, 2), 'debit': 0.0,
            #                    'product_id': product_id})
            #         move_line.append(revenue_line_vals)
            #         tot_revenue = tot_revenue + round(d_line.deffered_revenue, 2)
            #         # removed ''orchid_cc_id':cost_center'
            #     customer_line_vals = (
            #         0, 0,
            #         {'account_id': partner_account_id, 'partner_id': partner_id,
            #          'name': name, 'credit': 0.0, 'debit': tot_revenue})
            #     # removed ''orchid_cc_id':cost_center'
            #     deffered_line_vals = (
            #         0, 0,
            #         {'account_id': deffered_account_id, 'partner_id': partner_id,
            #          'name': name, 'credit': 0.0, 'debit': tot_revenue})
            #     # removed ''orchid_cc_id':cost_center'
            #     advance_line_vals = (
            #         0, 0,
            #         {'account_id': advance_account_id, 'partner_id': partner_id,
            #          'name': name, 'credit': tot_revenue, 'debit': 0.0})
            #     move_line.append(deffered_line_vals)
            #     move_line.append(advance_line_vals)
            #     move_line.append(customer_line_vals)
            #     move_vals       ['line_ids'] = move_line
            #     move_pool = self.env['account.move']
            #     move = move_pool.create(move_vals)
            #     move_id = move.id
            #     move.action_post
            #     self.write({'move_id': move_id})
            # else:
            #     raise ValidationError("Account/Jounral not set  !!!!")
        # self.kg_state = 'posted'


# Contract Attachment
class PropertyContAttachment(models.Model):
    _name = 'property.cont.attachment'
    _description = "Contract Attachment"

    name = fields.Char(string="Name", required=True)
    attachment_type_id = fields.Many2one('property.attachment.type', string="Type", required=True)
    attachment = fields.Binary(string="Attachment")
    remarks = fields.Text(string="Remarks")
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")


# Contract Closure
class PropertyContClosure(models.Model):
    _name = 'property.cont.closure'
    _description = "Contract Closure"

    name = fields.Char(string="Head", required=True)
    account_id = fields.Many2one('account.account', string='Account', required=True)
    balance = fields.Float(string="Balance", )
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    generate_entries = fields.Boolean('Generate Entries')
    generate_balance = fields.Float('Generate Entries')


# Contract Settle
class PropertyContSettle(models.Model):
    _name = 'property.cont.settle'
    _description = "Contract Settle"

    name = fields.Char(string="Reason", required=True)
    account_id = fields.Many2one('account.account', string='Account', required=True)
    amount = fields.Float(string="Amount", )
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")


class PropertySettle(models.Model):
    _name = 'property.settle'
    _description = "Contract Settlement"

    name = fields.Char(string="Name")
    amount = fields.Float(string="Amount", )
    cont_id = fields.Many2one('property.contract', ondelete='cascade', string="Contract")
    account_id = fields.Many2one('account.account', string="Account")


# Property Contract Type


class PropertyConType(models.Model):
    _name = 'property.con.type'
    _description = "Contract Type"

    name = fields.Char(string="Name", required="1")
    template_l = fields.Html(string="Left Template")
    template_r = fields.Html(string="Right Template")
    account_id = fields.Many2one("account.account", 'Account')
    agree_print = fields.Selection([('both', 'Both'), ('left', 'Left'), ('right', 'Right')], string="Print Format",
                                   default='both')
    is_residential = fields.Boolean(string="Is Residential")

    _sql_constraints = [('name_uniq', 'unique(name)', 'Name must be unique...!'), ]


class PropertyConTExpense(models.Model):
    _name = 'contract.expense.lines'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Contract Expense'

    contract_id = fields.Many2one('property.contract')
    name = fields.Char('Description')
    amount = fields.Float('Amount')
    type = fields.Selection([
        ('expense', 'Expense'),
        ('income', 'Income'),
    ], string='Type', default='expense')
    product_id = fields.Many2one('product.product', 'Service')
    date = fields.Date(string="Date", required=True)
    move_id = fields.Many2one('account.move', string="Journal", tracking=True)
    kg_state = fields.Selection([
        ('draft', 'Draft'),
        ('cancel', 'Cancel'),
        ('posted', 'Posted')], string='Status', default='draft')

    def create_payment_move(self):
        if self.contract_id.state in ('draft', 'post', 'renew'):
            raise ValidationError('Contract not Confirmed !!!!')
        elif self.move_id:
            raise ValidationError("Posted Journal Exist !!!!")
        else:
            for line in self:
                move_line_paid = []
                receipt_journal_id = self.env['account.journal'].browse(
                    int(self.env['ir.config_parameter'].sudo().get_param(
                        'property_management.receipt_journal_id')))
                payment_journal_id = self.env['account.journal'].browse(
                    int(self.env['ir.config_parameter'].sudo().get_param('property_management.payment_journal_id')))
                # defualt_journal_id = self.env['account.journal'].browse(
                #     int(self.env['ir.config_parameter'].sudo().get_param('property_management.receipt_journal_id')))

                if line.type == 'income':
                    cust_rec_acc_id = self.contract_id.customer_id and self.contract_id.customer_id.property_account_receivable_id and self.contract_id.customer_id.property_account_receivable_id.id
                    cust_bank_id = self.product_id.property_account_income_id and self.product_id.property_account_income_id.id
                    if not cust_bank_id:
                        raise ValidationError("No Income account defined inside the Service")
                    if not cust_rec_acc_id:
                        raise ValidationError("customer or customer receivable account not defined")
                    journal_id = payment_journal_id.id
                    move_pool = self.env['account.move']
                    vals_paid = {'journal_id': journal_id, 'date': line.date,
                                 'ref': line.name + _(' :: ') + str(line.contract_id.customer_id.name)}
                    line1 = (0, 0,
                             {'account_id': cust_bank_id, 'partner_id': line.contract_id.customer_id.id,
                              'name': line.name, 'credit': 0.0, 'debit': line.amount})
                    line2 = (0, 0,
                             {'account_id': cust_rec_acc_id, 'partner_id': line.contract_id.customer_id.id,
                              'name': line.name, 'credit': line.amount, 'debit': 0})
                    move_line_paid.append(line1)
                    move_line_paid.append(line2)
                    vals_paid['line_ids'] = move_line_paid
                    move1 = move_pool.create(vals_paid)
                    move1.action_post()
                    line.move_id = move1.id
                    line.kg_state = 'posted'
                if line.type == 'expense':
                    cust_rec_acc_id = self.contract_id.customer_id and self.contract_id.customer_id.property_account_receivable_id and self.contract_id.customer_id.property_account_receivable_id.id
                    cust_bank_id = self.product_id.property_account_expense_id and self.product_id.property_account_expense_id.id
                    if not cust_bank_id:
                        raise ValidationError("No Expense account defined inside the Service")
                    if not cust_rec_acc_id:
                        raise ValidationError("customer or customer receivable account not defined")
                    journal_id = receipt_journal_id.id
                    move_pool = self.env['account.move']
                    vals_paid = {'journal_id': journal_id, 'date': line.date,
                                 'ref': line.name + _(' :: ') + str(line.contract_id.customer_id.name)}
                    line1 = (0, 0,
                             {'account_id': cust_rec_acc_id, 'partner_id': line.contract_id.customer_id.id,
                              'name': line.name, 'credit': 0.0, 'debit': line.amount})
                    line2 = (0, 0,
                             {'account_id': cust_bank_id, 'partner_id': line.contract_id.customer_id.id,
                              'name': line.name, 'credit': line.amount, 'debit': 0})
                    move_line_paid.append(line1)
                    move_line_paid.append(line2)
                    vals_paid['line_ids'] = move_line_paid
                    move1 = move_pool.create(vals_paid)
                    move1.action_post()
                    line.move_id = move1.id
                    line.kg_state = 'posted'
