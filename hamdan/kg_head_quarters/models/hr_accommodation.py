from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError


class HrAccommodation(models.Model):
    _name = 'hr.accommodation'
    _description = 'Accommodation'
    # _rec_name = 'employee_id'
    _inherit = 'mail.thread'

    name = fields.Char(string="Name", copy=False,default="New")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    joining_date = fields.Date(string="Joining Date", related='employee_id.joining_date')
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    accommodation_address = fields.Char(string="Accomodation Address")
    acc_date = fields.Date(string="Rent Date", default=fields.Date.today())
    location = fields.Many2one('res.country.state', string="Location")
    rent = fields.Monetary(string="Rent", )
    rent_paid = fields.Boolean(string="Payment", default=False)
    ticket_ids = fields.One2many('hr.airticket', 'accommodation_id', string="Air Ticket Details")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    employee_account_id = fields.Many2one('account.account', string="Credit Account")
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    journal_id = fields.Many2one('account.journal', string="Journal")
    air_ticket_date = fields.Date(string="Date", default=fields.Date.today())
    total_air_fare = fields.Monetary(string="Total Fare", compute='_compute_air_fare')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('request', 'Request'),
        ('validate', 'Validate'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.accommodation.seq')
        return super(HrAccommodation, self).create(vals_list)

    @api.depends('ticket_ids.air_fare')
    def _compute_air_fare(self):
        self.total_air_fare = False
        self.total_air_fare = sum(rec.air_fare for rec in self.ticket_ids)

    def request_accommodation_expense(self):
        """ Action for Requesting expense"""
        for rec in self:
            rec.state = 'request'
        real_estate = self.env['property.booking'].create({
            'customer_id': self.employee_id.related_contact_ids[0].id,
            'company_id': self.employee_id.company_id.id,
            'date': self.acc_date
        })
        body = _('A property booked for %s', self.employee_id.name)
        self.message_post(body=body)

    def cancel_accommodation_expense(self):
        """ Action for cancelling expense"""
        for rec in self:
            rec.state = 'cancel'

    def approve_accommodation_expense(self):
        """ Action for approving the expense Request"""
        for rec in self:
            rec.state = 'validate'

    def approve_account_manager(self):
        """ Action for approving the expense Request"""
        for rec in self:
            if rec.company_id.allow_probation_benefits:
                states = ['open', 'probation']
            else:
                states = ['open']
            contract_obj = rec.employee_id.contract_ids.filtered(lambda x: x.state in states)
            if not contract_obj:
                raise UserError(_("You must Define a contract for employee"))
            else:
                if not self.employee_account_id or not self.debit_account_id or not self.journal_id:
                    raise UserError(_("You must enter Debit account & Credit account and journal to approve"))
            timenow = fields.Date.today()
            if rec.rent and not rec.rent_paid:
                accomodation_amount = rec.rent
                journal_id = rec.journal_id.id
                debit_account_id = rec.debit_account_id.id
                credit_account_id = rec.employee_account_id.id
                debit_vals = {
                    'name': 'Accommodation' + '' + rec.employee_id.name,
                    'account_id': debit_account_id,
                    'journal_id': journal_id,
                    'date': timenow,
                    'debit': accomodation_amount > 0.0 and accomodation_amount or 0.0,
                    'credit': accomodation_amount < 0.0 and -accomodation_amount or 0.0,

                }
                credit_vals = {
                    'name': 'Accommodation' + '' + rec.employee_id.name,
                    'account_id': credit_account_id,
                    'journal_id': journal_id,
                    'date': timenow,
                    'debit': accomodation_amount < 0.0 and -accomodation_amount or 0.0,
                    'credit': accomodation_amount > 0.0 and accomodation_amount or 0.0,

                }
                vals = {
                    'name': 'Accommodation Expense' + ' ' + rec.employee_id.name,
                    'narration': rec.employee_id.name,
                    'ref': rec.employee_id.name,
                    'journal_id': journal_id,
                    'date': timenow,
                    'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
                }
                move = self.env['account.move'].create(vals)
            if rec.ticket_ids:
                for ticket in rec.ticket_ids:
                    if not ticket.payment:
                        ticket_amount = ticket.air_fare,
                        air_name = ticket.employee_id.name
                        reference = ticket.airways_no
                        journal_id = rec.journal_id.id
                        debit_account_id = rec.debit_account_id.id
                        credit_account_id = rec.employee_account_id.id
                        debit_vals = {
                            'name': 'AirTicket Expense' + ' ' + rec.employee_id.name,
                            'account_id': debit_account_id,
                            'journal_id': journal_id,
                            'date': timenow,
                            'debit': ticket_amount[0] > 0.0 and ticket_amount[0] or 0.0,
                            'credit': ticket_amount[0] < 0.0 and -ticket_amount[0] or 0.0,

                        }
                        credit_vals = {
                            'name': 'AirTicket Expense' + ' ' + rec.employee_id.name,
                            'account_id': credit_account_id,
                            'journal_id': journal_id,
                            'date': timenow,
                            'debit': ticket_amount[0] < 0.0 and -ticket_amount[0] or 0.0,
                            'credit': ticket_amount[0] > 0.0 and ticket_amount[0] or 0.0,

                        }
                        vals = {
                            'name': 'AirTicket Expense' + ' ' + rec.employee_id.name,
                            'narration': air_name,
                            'ref': reference,
                            'journal_id': journal_id,
                            'date': timenow,
                            'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
                        }
                        move = self.env['account.move'].create(vals)
                        ticket.payment = True
            rec.state = 'approve'

    def reject_account_manager(self):
        """ Action for rejecting expense"""
        for rec in self:
            rec.state = 'reject'

    def reject_accommodation_expense(self):
        """ Action for rejecting expense"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'


class AirTicket(models.Model):
    _name = 'hr.airticket'
    _description = 'Air Ticket'

    employee_id = fields.Many2one('hr.employee', string='Employee')
    accommodation_id = fields.Many2one('hr.accommodation', string="Accommodation")
    airways_no = fields.Char(string="Airways")
    from_location = fields.Many2one('res.country', string="From Location")
    to_location = fields.Many2one('res.country', string="To Location")
    air_fare = fields.Monetary(string="Air Fare", )
    date = fields.Date(string="Date")
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    payment = fields.Boolean(string="Paid", default=False)
    ticket_attachment = fields.Many2many(
        'ir.attachment', 'ticket_attachment_rel',
        'ticket_ref', 'attach_ref1',
        string="Attachment",
        help='You can attach the copy of Ticket')
