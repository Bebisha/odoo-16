from datetime import datetime, date, timedelta
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import float_compare
from odoo.tools.float_utils import float_round
from odoo.tools.translate import _


class ComboEncash(models.Model):
    _name = 'combo.encash'
    _description = 'Leave Encashment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _translate = True

    @api.model
    def _default_currency(self):
        return self.env.user.company_id.currency_id

    @api.depends('holiday_status_id', 'no_of_days', 'employee_id')
    def comp_name(self):
        for record in self:
            name = _("Leave Encashment of %s : %.2f %s to %s") % (record.holiday_status_id.name,
                                                                  record.no_of_days,
                                                                  'days',
                                                                  record.employee_id.name) or '/'
            record.name = name

    name = fields.Char('Name', readonly=True, states={'draft': [('readonly', False)]}, compute='comp_name', store=True)
    employee_id = fields.Many2one('hr.employee', 'Employee', track_visibility='onchange',readonly=True,states={'draft': [('readonly', False)]}, )
    holiday_status_id = fields.Many2one('hr.leave.type', 'Type', track_visibility='onchange', readonly=True,
                                        states={'draft': [('readonly', False)]}, )
    leave_id = fields.Many2one('hr.leave.allocation', 'Leave', track_visibility='onchange', readonly=True,
                               states={'draft': [('readonly', False)]}, )
    no_of_days = fields.Integer('No of Days/Hours', readonly=True, states={'draft': [('readonly', False)]},
                                default=False, track_visibility='onchange')
    date = fields.Date('Date', default=fields.Date.context_today, readonly=True)
    currency_id = fields.Many2one('res.currency', string='Currency', default=_default_currency,
                                  track_visibility='always', readonly=True, states={'draft': [('readonly', False)]})
    company_id = fields.Many2one('res.company', string='Company', change_default=True, required=True, readonly=True,
                                 states={'draft': [('readonly', False)]},
                                 default=lambda self: self.env['res.company']._company_default_get('combo.encash'))
    daily_wage = fields.Monetary('Basic Wage', readonly=True, states={'draft': [('readonly', False)]},help="Basic Wage of the employee" )
    total_wage = fields.Monetary('Total Amount', compute='comp_total', store=True)
    state = fields.Selection([('draft', 'Draft'), ('appr', 'Requested'), ('finance_approval', 'Approved'),
                              ('cancel', 'Cancelled')], 'State', default='draft', track_visibility='onchange')


    @api.onchange('employee_id')
    def onchange_employee_id(self):
        self.holiday_status_id = False
        self.leave_id = False
        self.no_of_days = 0
        self.daily_wage = 0
        self.total_wage = 0

        if self.employee_id and self.employee_id.contract_id:
            self.daily_wage = self.employee_id.contract_id.wage
        elif self.employee_id and not self.employee_id.contract_id:
            raise ValidationError(_('No Contract available for this employee.'))





    @api.depends('daily_wage', 'no_of_days', 'employee_id')
    def comp_total(self):
        for record in self:
            round_curr = record.currency_id.round
            wage = 0
            if record.holiday_status_id and record.employee_id:
                leave_days = record.holiday_status_id.remaining_leaves
                if record.no_of_days < 0 or record.no_of_days > leave_days or record.no_of_days > leave_days:
                    record.no_of_days = False or None
                    raise ValidationError(_('The number of remaining leaves is not sufficient for this leave type.\n'
                                            'Please also check the leaves waiting for validation.'))

                # record.daily_wage = round_curr(record.employee_id.contract_id.wage)
                if record.employee_id and record.employee_id.contract_id:
                    wage = round_curr(record.daily_wage * record.no_of_days * (12 / 365))
                record.total_wage = wage

    @api.model
    def create(self, vals):
        if vals['no_of_days'] == 0:
            raise ValidationError(_('Please check number of days and the leaves waiting for validation.'))
        res = super(ComboEncash, self).create(vals)
        return res

    def cancel(self):
        for record in self:
            if record.leave_id:
                record.leave_id.action_refuse()
            record.state = 'cancel'

    def reset(self):
        for record in self:
            record.state = 'draft'

    def approve(self):
        for record in self:
            record.state = 'appr'

    def finance_approve(self):
        for record in self:
            leave_days = record.holiday_status_id.remaining_leaves
            if record.no_of_days < 0 or record.no_of_days > leave_days or record.no_of_days > leave_days:
                record.no_of_days = False or None
                raise ValidationError(_('The number of remaining leaves is not sufficient for this leave type.\n'
                                        'Please also check the leaves waiting for validation.'))

            leave = self.env['hr.leave'].create({'holiday_status_id':record.holiday_status_id.id,
                                                 'employee_id':record.employee_id.id,
                                                 'number_of_days':record.no_of_days,
                                                 'name':'Leave Encashment',
                                                 })
            leave.action_approve()
            leave.action_validate()
            record.state = 'finance_approval'
