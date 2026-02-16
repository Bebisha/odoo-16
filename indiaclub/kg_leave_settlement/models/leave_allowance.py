# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from datetime import datetime, timedelta, date
import re


class LeaveSettlement(models.Model):
    _name = 'leave.allowance'
    _description = 'Leave Allowances'

    name = fields.Char(string='Label')
    days = fields.Float(string='No. Of Days')
    amount = fields.Float(string='Amount',digits=(16, 2))
    month_days = fields.Integer(string='Month Days',default='31')
    old_contract = fields.Boolean(string='Old Contract')
    leave_date = fields.Date('Date')

    leave_settlement_id = fields.Many2one('leave.settlement', 'Leave Settlement')
    allowance_type = fields.Selection([('accumulated','Accumulated'),('event','Event/Functions'),("salary", "Salary"),('deduction','Deduction')],string="Allowance Type")


    @api.depends('days', 'old_contract', 'allowance_type', 'leave_settlement_id')
    @api.onchange('days', 'old_contract', 'allowance_type', 'leave_settlement_id')
    def _onchange_days(self):
        for rec in self:
            if rec.days and rec.leave_settlement_id and rec.allowance_type:
                if not rec.old_contract:
                    amount = rec.leave_settlement_id.employee_id.contract_id.wage + rec.leave_settlement_id.employee_id.contract_id.l10n_ae_other_allowances
                    if rec.allowance_type == 'accumulated' or rec.allowance_type == 'event':
                        per_day = (amount * 12) / 365
                        rec.amount = per_day * rec.days
                    elif rec.allowance_type == 'salary':
                        per_day = amount / self.month_days
                        rec.amount = per_day * rec.days
                    elif rec.allowance_type == 'deduction':
                        per_day = (amount * 12) / 365
                        rec.amount = per_day * rec.days

                else:
                    contract = self.env['hr.contract'].search([
                        ('employee_id', '=', rec.leave_settlement_id.employee_id.id),
                        ('state', '=', 'close')],
                        order='date_end desc',
                        limit=1)
                    if contract:
                        old_amount = contract.wage + contract.l10n_ae_other_allowances
                        if rec.allowance_type == 'accumulated' or rec.allowance_type == 'event':
                            old_per_day = (old_amount * 12) / 365
                            rec.amount = old_per_day * rec.days
                        elif rec.allowance_type == 'salary':
                            old_per_day = old_amount / self.month_days
                            rec.amount = old_per_day * rec.days
                        elif rec.allowance_type == 'deduction':
                            old_per_day = (old_amount * 12) / 365
                            rec.amount = old_per_day * rec.days
