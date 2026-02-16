from email.policy import default

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class Travelticket(models.Model):
    _name = 'hr.travel.ticket'
    _description = 'Travel Ticket'
    _rec_name = 'name'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(default='New', string='Name', copy=False, help="Sequence")
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                  default=lambda self: self.env.user.employee_id.id, reuired=True)
    employee_manager_id = fields.Many2one('hr.employee', 'Employee Manager', related='employee_id.parent_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    ticket_allowance = fields.Monetary(string='Ticket Allowance', store=True, readonly=True)
    travel_sector = fields.Many2one('travel.location', readonly=True)
    requesting_date = fields.Date(string="Request Date", default=fields.Date.today())
    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    notes = fields.Html(string="Description")
    hr_user = fields.Many2one("res.users", store=True, compute='get_users')
    division_user = fields.Many2one("res.users", store=True, compute='get_users')
    ceo_user = fields.Many2one("res.users", store=True, compute='get_users')
    currency_id = fields.Many2one('res.currency', string='Currency', required=True, help="Currency",
                                  default=lambda self: self.env.user.company_id.currency_id)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),
        ('cancel', 'Cancelled'),
    ], default='draft', string='Status', tracking=True, copy=False, readonly=False)
    purpose_of_travel = fields.Char('Purpose Of Travel')
    leave_id = fields.Many2one('hr.leave', "Leave")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True)
    travel_enquiry_id = fields.Many2one('sale.enquiry')
    mode_of_travel = fields.Selection(
        [("one_way", "One Way"), ("round_trip", "Round Trip"), ('multi_city', 'Multi city')],
        string="Mode Of Travel",
        default="round_trip",
        tracking=True, help='Mode Of Travel')
    travel_medium = fields.Many2one('travel.medium', string='Travel Medium', compute='compute_travel_medium')
    flight_type = fields.Selection([('domestic', 'Domestic'), ('inter', 'International')], string="Trip Type",
                                   default="domestic")
    facilities = fields.Selection(related='employee_id.facilities')
    payroll_transaction_id = fields.Many2one('payroll.transaction', 'Payroll Transaction')
    effective_date = fields.Date(default=fields.Date.today(), required=True, string="Payroll Effective Date",
                                 Tracking=True)
    remarks = fields.Char("Remarks", required=True)

    def request(self):
        self.is_req_for_approval = False

    @api.onchange('employee_id')
    def onchange_employee_id(self):
        if self.employee_id:
            leave_id = self.leave_id
            travel_sector = self.leave_id.to_location
            if not leave_id:
                ticket_allowance = self.employee_id.travel_allowance
                travel_sector = self.employee_id.eligible_sector
            if self.leave_id.annual_leave:
                ticket_allowance = self.employee_id.travel_allowance

            elif self.leave_id.business_trip_leave:
                ticket_allowance = self.employee_id.business_allowance
            self.ticket_allowance = ticket_allowance
            self.travel_sector = travel_sector

    @api.depends('employee_id')
    def compute_travel_medium(self):
        for rec in self:
            contract_id = self.env['hr.contract'].search(
                [('employee_id', '=', rec.employee_id.id), ('state', 'in', ['open','probation'])], limit=1)
            rec.travel_medium = contract_id.travel_medium
            if not contract_id:
                rec.travel_medium = False
            # else:
            #     rec.contract_id = False

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.air.ticket')
        return super(Travelticket, self).create(vals_list)

    @api.depends('employee_manager_id')
    def get_users(self):
        """ Function for fetching responsible users for approve"""
        get_param = self.env['ir.config_parameter'].sudo().get_param
        for rec in self:
            if rec.employee_manager_id:
                rec.division_user = rec.employee_manager_id and rec.employee_manager_id.user_id and rec.employee_manager_id.user_id.id or False
            rec.hr_user = int(get_param('kg_head_quarters.hr_user'))
            rec.ceo_user = int(get_param('kg_head_quarters.ceo_user'))

    def approve(self):
        res = super(Travelticket, self).approve()
        self = self.with_context(active_id=self.id, active_model=self._name)
        approval_vals = self.approvals_json
        if not approval_vals.get('next_approval'):
            self.request_ticket()
        return res

    def request_ticket(self):
        """ Action for Requesting travel ticket"""
        for rec in self:
            if rec.is_done == False:
                raise ValidationError(_("Please get the request Approved before Confirmation"))
            rec.state = 'confirm'

    def cancel_ticket(self):
        """ Action for cancelling ticket"""
        for rec in self:
            rec.state = 'cancel'
            rec.travel_enquiry_id.action_cancel()
            rec.payroll_transaction_id.cancel_pt()

    def reject_ticket(self):
        """ Action for rejecting ticket"""
        for rec in self:
            rec.state = 'reject'

    def reset_to_draft(self):
        """ Action for reset the request to draft"""
        for rec in self:
            rec.state = 'draft'
            rec.approval_state = 'draft'
            req = rec.with_context(active_id=rec.id, active_model=rec._name)
            approval_vals = req.approval_id._get_initial_approval_structure()
            req._update_approval_state('request', approval_vals)
            self.travel_enquiry_id.with_context(force_delete=True).unlink()

    def validate_ticket(self):
        '''Creates a travel enquiry'''
        for rec in self:
            location_id = rec.leave_id.from_location
            location_dest_id = rec.leave_id.to_location
            if rec.leave_id.employee_count > 1:
                location_id = rec.employee_id.from_location
                location_dest_id = rec.employee_id.eligible_sector

            travel_enquiry = self.env['sale.enquiry'].create({
                'partner_id': rec.employee_id.user_partner_id.id,
                'email': rec.employee_id.user_partner_id.email,
                'phone': rec.employee_id.user_partner_id.phone,
                'company_id': rec.employee_id.company_id.id,
                'hr_travel_ticket': rec.id,
                'transport_line_ids': [
                    (0, 0, {
                        'customer_id': rec.employee_id.user_partner_id.id,
                        'dob': rec.employee_id.birthday,
                        'passenger_type': 'adult',
                        'flight_type': rec.flight_type,
                        'civil_id': rec.employee_id.identification_id,
                        'passport_number': rec.employee_id.passport_id,
                        'mode_of_travel': rec.leave_id.mode_of_travel,
                        'date_of_travel': rec.requesting_date,
                        'location_id': location_id.id,
                        'location_dest_id': location_dest_id.id,
                        'price': rec.ticket_allowance
                    }
                     )]
            })
            self.travel_enquiry_id = travel_enquiry.id
            airtickect_sal_rule = self.env['ir.config_parameter'].sudo().get_param(
                'kg_head_quarters.ticket_sal_rule_id')
            if not airtickect_sal_rule or airtickect_sal_rule == '0':
                raise ValidationError(_("Please configure a Salary Rule for Leave Salary in the settings."))

        vals = {
            'employee_id': rec.employee_id.id,
            'salary_rule_id': int(airtickect_sal_rule),
            'amount': rec.ticket_allowance,
            'date': fields.date.today(),
            'effective_date': rec.effective_date,
            'notes': rec.remarks,
            # 'contract_id': rec.contract_id.id,
            'state': 'approve',
            'air_ticket_id': rec.id,
            'ref': rec.name
        }
        payroll_transaction = self.env['payroll.transaction'].create(vals)
        rec.payroll_transaction_id = payroll_transaction.id

    def get_travel_enquiry(self):
        self.ensure_one()
        travel_enquiry = self.env['sale.enquiry'].search([('hr_travel_ticket', '=', self.id)])
        return {
            'type': 'ir.actions.act_window',
            'name': 'Travel Enquiry',
            'view_mode': 'tree,form',
            'res_model': 'sale.enquiry',
            'domain': [('id', '=', self.travel_enquiry_id.id)],
            'context': "{'create': False}"
        }
