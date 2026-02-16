from odoo import api, fields, models, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES


class OMAllowanceCombination(models.Model):
    _name = 'om.allowance.combination'
    _description = 'OM Allowance Combination'
    _inherit = ['approval.mixin', 'mail.thread']

    name = fields.Char('Name', required=True)
    facilities = fields.Selection([('by_employee', 'All Managed by Employees'),
                                   ('food_accommodation', 'Company Provided Accommodation and Food'),
                                   ('transport_accommodation', 'Company Provided Transport and Food'),
                                   ('accommodation', 'Company Provided Accommodation'),
                                   ('client', 'Managed buy Client'),
                                   ], required=True)
    category = fields.Selection(
        [('officers', 'Officers & Others'), ('managers', 'Managers'), ('top_executive', 'Top Executives')],
        required=True)
    ticket_type = fields.Selection([('air', 'Air'),
                                    ('air_bus', 'Air and Bus'),
                                    ('air_taxi', 'Air and Taxi'),
                                    ('bus', 'Bus'),
                                    ('company_car', 'Company Car'),
                                    ('rental_car', 'Rental Car')], required=True)
    company_id = fields.Many2one('res.company', string='Company', required="1", default=lambda self: self.env.company)
    allowance = fields.Float(string='Allowance per Day')
    company_currency_id = fields.Many2one(related='company_id.currency_id')
    alw_per_day = fields.Monetary(string="Allowance per Day", currency_field='company_currency_id')
    state = fields.Selection(
        [('draft', 'Draft'), ('validate', 'Validate'), ('approve', 'Approved'), ('reject', 'Rejected'),
         ('cancel', 'Canceled')],
        string='Status',
        required=True,
        readonly=True, tracking=True, default='draft')
    region_id = fields.Many2one('om.region', string="Region")
    is_domestic_international = fields.Selection([('domestic', 'Domestic'), ('international', 'International')],
                                                 default='domestic', required=True, string="Domestic/International")
    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    is_req_for_approval = fields.Boolean(default=True, copy=False)

    def cancel(self):
        """ functionality of canceling transfer request"""
        for rec in self:
            rec.state = 'cancel'

    def request(self):
        res = super(OMAllowanceCombination, self).request()
        for rec in self:
            rec.is_req_for_approval = False
            rec.state = 'validate'
        return res

    def approve(self):
        res = super(OMAllowanceCombination, self).approve()
        next_approval = self.approvals_json.get('next_approval', False)
        if not next_approval:
            self.state = 'approve'
        return res

    def reset(self):
        res = super(OMAllowanceCombination, self).approve()
        for rec in self:
            rec.state = 'draft'
            rec.is_req_for_approval = True
        return res

    def reject(self):
        res = super(OMAllowanceCombination, self).reject()
        for rec in self:
            rec.state = 'reject'
        return res
