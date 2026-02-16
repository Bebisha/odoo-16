# -*- coding: utf-8 -*-
from email.policy import default

from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError


class OfficialMission(models.Model):
    _name = 'official.mission'
    _description = 'Official Mission'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char(string="Name", default='New')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    employee_designation_id = fields.Many2one('hr.job', string='Position Title', related='employee_id.job_id')
    employee_dept_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id')
    company_id = fields.Many2one('res.company', string='Company', related='employee_id.company_id')
    date = fields.Date(string='Doc Date', default=fields.Date.today(), help="Date")
    category = fields.Selection(
        [('officers', 'Officers & Others'), ('managers', 'Managers'), ('top_executive', 'Top Executives')],
        related='employee_id.category')
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('reject', 'Rejected'),
         ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')

    is_domestic_international = fields.Selection(
        [('domestic', 'Domestic'), ('international', 'International')], default='international',
        string="Domestic/International", store=True)

    facilities = fields.Selection([('by_employee', 'All Managed by Employees'),
                                   ('food_accommodation', 'Company Provided Accommodation and Food'),
                                   ('transport_accommodation', 'Company Provided Transport and Food'),
                                   ('accommodation', 'Company Provided Accommodation'),
                                   ('client', 'Managed by Client'),
                                   ], required=True, )

    ticket_type = fields.Selection([('air', 'Air'),
                                    ('air_bus', 'Air and Bus'),
                                    ('air_taxi', 'Air and Taxi'),
                                    ('bus', 'Bus'),
                                    ('company_car', 'Company Car'),
                                    ('rental_car', 'Rental Car')], required=True, )
    financial_class = fields.Selection([('economy', 'Economy'),
                                        ('premium_economy', 'Premium Economy'),
                                        ('business', 'Business'),
                                        ('first_class', 'First Class')], required=True, )
    dest_location = fields.Char(string='To Location', required=True)
    start_date = fields.Date(string="Start Date", required=True, Tracking=True)
    end_date = fields.Date(string="End Date", required=True, Tracking=True)
    reason = fields.Text(string='Determinants', required=True)
    dept_head_id = fields.Many2one('hr.employee', string='Department Head', related='employee_id.parent_id')
    cost_center_id = fields.Many2one('res.company', string="Cost Center", required=True)
    travel_mode = fields.Selection([('one_way', 'One Way'),
                                    ('two_way', 'Two Way')], required=True)
    from_location_id = fields.Many2one('travel.location', string='From Sector', help='From Location', required=True)
    to_location_id = fields.Many2one('travel.location', string='To Sector', help='To Location', required=True)
    # from_sector_id = fields.Many2one('res.country.state', string="From Sector", required=True)
    # to_sector_id = fields.Many2one('res.country.state', string="To Sector", required=True)
    travel_start_date = fields.Datetime(string="Travel Start Date", required=True, Tracking=True)
    travel_end_date = fields.Datetime(string="Travel End Date", required=True, Tracking=True)
    allowance = fields.Float(string='Allowance per Day')
    company_currency_id = fields.Many2one(related='company_id.currency_id')
    alw_per_day = fields.Monetary(string="Allowance per Day", currency_field='company_currency_id',
                                  compute='_compute_allowance')
    alw_combination_id = fields.Many2one('om.allowance.combination', string="Allowance Combination",
                                         compute='_compute_allowance')

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)

    region_id = fields.Many2one('om.region', string="Region")
    document_no = fields.Char(string='Document No')
    approval_user_ids = fields.Many2many('res.users', 'approval_user_ids_rel', string="Permitted approvers",
                                         compute='_compute_approval_user_ids')

    @api.depends('approval_id')
    def _compute_approval_user_ids(self):
        for rec in self:
            if rec.approval_id:
                rec.approval_user_ids = rec.approval_id.approval_lines.mapped('user_ids')
            else:
                rec.approval_user_ids = False

    @api.model_create_multi
    def create(self, vals_list):
        """ assigning the sequence for the record """
        for vals in vals_list:
            for vals in vals_list:
                vals['name'] = self.env['ir.sequence'].next_by_code('official.mission.seq')
                vals['document_no'] = self.env['ir.sequence'].next_by_code('official.mission.doc')
        return super(OfficialMission, self).create(vals_list)

    def cancel(self):
        """ functionality of canceling transfer request"""
        for rec in self:
            rec.state = 'cancel'

    def request(self):
        res = super(OfficialMission, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def approve(self):
        res = super(OfficialMission, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.state = 'approve'
        return res

    def reset(self):
        res = super(OfficialMission, self).reset()
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
        return res

    def reject(self):
        res = super(OfficialMission, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res

    @api.onchange('is_domestic_international')
    def onchange_is_domestic_international(self):
        for rec in self:
            if rec.is_domestic_international and rec.is_domestic_international == 'domestic':
                rec.region_id = False

    @api.depends('ticket_type', 'category', 'facilities', 'is_domestic_international', 'region_id')
    def _compute_allowance(self):
        for rec in self:
            if rec.facilities and rec.category and rec.ticket_type and rec.company_id:
                domain = [
                    ('ticket_type', '=', rec.ticket_type),
                    ('category', '=', rec.category),
                    ('facilities', '=', rec.facilities),
                    ('state', '=', 'approve'),
                    ('company_id', '=', rec.company_id.id),
                    ('is_domestic_international', '=', rec.is_domestic_international)
                ]
                if rec.is_domestic_international == 'international':
                    domain.append(('region_id', '=', rec.region_id.id))
                else:
                    domain.append(('region_id', '=', False))

                allw = self.env['om.allowance.combination'].sudo().search(domain, limit=1)

                rec.alw_per_day = allw.alw_per_day
                rec.alw_combination_id = allw.id
            else:
                rec.alw_per_day = 0
                rec.alw_combination_id = False

    @api.constrains('start_date', 'end_date', 'travel_start_date', 'travel_end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.start_date > record.end_date:
                raise ValidationError("Start Date cannot be greater than End Date.")

            if record.travel_start_date and record.travel_end_date and record.travel_start_date > record.travel_end_date:
                raise ValidationError("Travel Start Date cannot be greater than Travel End Date.")

    def button_amendment(self):
        return {
            'name': 'Official Mission Amendment',
            'type': 'ir.actions.act_window',
            'res_model': 'official.mission.amendment',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_official_mission_id': self.id,
                'default_current_travel_start_date': self.travel_start_date,
                'default_current_travel_end_date': self.travel_end_date,
                'default_current_start_date': self.start_date,
                'default_current_end_date': self.end_date,
                'default_new_travel_start_date': self.travel_start_date,
                'default_new_travel_end_date': self.travel_end_date,
                'default_new_start_date': self.start_date,
                'default_new_end_date': self.end_date,

            }, }

    @api.onchange('employee_id')
    def onchange_employee(self):
        for rec in self:
            if rec.employee_id:
                contract = rec.employee_id.contract_ids.filtered(lambda x: x.state in ['open','probation'])[:1]
                rec.from_location_id = contract.from_location.id
                rec.to_location_id = contract.to_location.id

    # @api.onchange('approval_id')
    # def onchange_approval_id(self):
    #     domain = {
    #         'domain': {
    #             'approval_id': [
    #                 ('res_model_name', '=', 'official.mission')
    #             ]
    #         }
    #     }
    #     return domain


from odoo import api, fields, models, _


class OfficialMissionAmendment(models.TransientModel):
    _name = 'official.mission.amendment'
    _description = 'Official Mission Amendment'

    official_mission_id = fields.Many2one('official.mission')
    current_travel_start_date = fields.Datetime(string="Current Travel Start Date", required=True)
    current_travel_end_date = fields.Datetime(string="Current Travel End Date", required=True)
    current_start_date = fields.Date(string="Current Start Date", required=True)
    current_end_date = fields.Date(string="Current End Date", required=True)
    new_travel_start_date = fields.Datetime(string="New Travel Start Date", required=True)
    new_travel_end_date = fields.Datetime(string="New Travel End Date", required=True)
    new_start_date = fields.Date(string="New Start Date", required=True)
    new_end_date = fields.Date(string="New End Date", required=True)

    def om_amendment(self):
        changes = []
        # Check and add messages for changes
        if self.current_travel_start_date != self.new_travel_start_date:
            changes.append(
                f"Travel Start Date changed: {self.current_travel_start_date} → {self.new_travel_start_date}")

        if self.current_travel_end_date != self.new_travel_end_date:
            changes.append(f"Travel End Date changed: {self.current_travel_end_date} → {self.new_travel_end_date}")

        if self.current_start_date != self.new_start_date:
            changes.append(f"Start Date changed: {self.current_start_date} → {self.new_start_date}")

        if self.current_end_date != self.new_end_date:
            changes.append(f"End Date changed: {self.current_end_date} → {self.new_end_date}")
        # Update official mission fields
        self.official_mission_id.travel_start_date = self.new_travel_start_date
        self.official_mission_id.travel_end_date = self.new_travel_end_date
        self.official_mission_id.start_date = self.new_start_date
        self.official_mission_id.end_date = self.new_end_date
        print("aaaaaaaaaaaa")
        # Post message only if there are changes
        if changes:
            message = f"Travel dates have been Changed by {self.env.user.name}.\n" + "\n".join(changes)
            self.official_mission_id.message_post(body=message)
