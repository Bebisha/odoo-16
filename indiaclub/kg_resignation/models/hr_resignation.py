# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from datetime import datetime, timedelta, date
import re


class HRResignation(models.Model):
    """ Employee Resignation """
    _name = 'hr.resignation'
    _description = 'hr.resignation'
    _inherit = 'mail.thread'
    _rec_name = 'name'

    name = fields.Char(string='Ref', default=lambda self: _('New'), readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    date_join = fields.Date(string='Date Joining', related='employee_id.kg_date_of_joining')
    date_last_working = fields.Date(string='Last working day')
    total_service = fields.Char(string='Total Service', compute='_compute_total_service')
    contract_id = fields.Many2one('hr.contract', string='Contract', related='employee_id.contract_id')
    working_days = fields.Char(string='Working Days')
    is_pending_sal = fields.Boolean(string='Is pending Sal', compute='_compute_is_pending_sal')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    date_today = fields.Date(string='Date', default=date.today())
    gratuity_amount = fields.Float(string='Gratuity Amount', compute='_compute_calculate_gratuity')
    resignation_line_ids = fields.One2many('hr.resignation.line', 'resignation_id', string='Resignation Lines')
    ceo_name = fields.Char(string='CEO Name', compute='_compute_ceo_name',store=True)

    @api.depends('employee_id')
    def _compute_ceo_name(self):
        ceo_job_id = self.env['hr.job'].search([('name', '=ilike', 'Chief Executive Officer')], limit=1)
        if ceo_job_id:
            ceo_employee = self.env['hr.employee'].search([('job_id', '=', ceo_job_id.id)], limit=1)
            if ceo_employee:
                self.ceo_name = ceo_employee.name
        else:
            self.ceo_name = 'BHARAT MULJIMAL CHACHARA'


    @api.model
    def create(self, vals):
        """ Employee resignation sequence number"""
        if vals.get('name', _('New')) == _('New'):
            sequence = self.env['ir.sequence'].next_by_code('resignation.sequence') or _('New')
            today = fields.Date.context_today(self)
            month = today.strftime('%m')
            year = today.strftime('%Y')
            sequence_number = sequence.split('/')[-1]
            vals['name'] = f"ICD/F_Stmt/{month.zfill(2)}/{year}/{sequence_number}"
        return super(HRResignation, self).create(vals)

    @api.depends('date_join', 'date_last_working')
    def _compute_total_service(self):
        """ compute employee total service """
        for resignation in self:
            if resignation.date_join and resignation.date_last_working:
                date_join = resignation.date_join
                date_last_working = resignation.date_last_working
                total_days = (date_last_working - date_join).days+1
                years = total_days // 365
                remaining_days = total_days % 365
                resignation.total_service = f"{years} Years and {remaining_days} Days"
            else:
                resignation.total_service = False

    @api.depends('resignation_line_ids.type')
    def _compute_is_pending_sal(self):
        """ Compute is_pending_sal based on resignation_line_ids.type """
        for resignation in self:
            resignation.is_pending_sal = any(line.type == 'pending_sal' for line in resignation.resignation_line_ids)

    @api.onchange('date_last_working')
    def _onchange_date_last_working(self):
        """ onchange, To get the employee worked days current month """
        if self.date_last_working:
            start_date = datetime(self.date_last_working.year, self.date_last_working.month, 1).date()
            end_date = self.date_last_working
            working_days = self._get_working_days(start_date, end_date)
            self.working_days = working_days

    def _get_working_days(self, start_date, end_date):
        """ To get the working days of current month """
        working_days = 0
        current_date = start_date
        while current_date <= end_date:
            if current_date.weekday() < 7:
                working_days += 1
            current_date += timedelta(days=1)
        return working_days

    def action_compute(self):
        """ button compute, To set the employee's pending salary based on worked days """
        for resignation in self:
            for line in resignation.resignation_line_ids:
                if line.type == 'pending_sal':
                    amount = self.contract_id.total_sal * 12 * int(self.working_days) / 365
                    line.amount = amount

    @api.depends('total_service')
    def _compute_calculate_gratuity(self):
        """ compute, gratuity days calculation """
        for record in self:
            total_service_str = record.total_service
            if total_service_str:
                match = re.match(r'(\d+) Years and (\d+) Days', total_service_str)
                if match:
                    years = int(match.group(1))
                    days = int(match.group(2))
                    if years < 5:
                        gratuity_amount = years * 21 + days * 21 / 366
                    else:
                        gratuity_amount = (5 * 21) + ((years - 5) * 30) + days * 30 / 366
                    record.gratuity_amount = gratuity_amount
                else:
                    record.gratuity_amount = 0
            else:
                record.gratuity_amount = 0

    def action_print_pdf(self):
        """ Action button to print the PDF report of employee Gratuity """
        return self.env.ref('kg_resignation.action_report_employee_gratuity_id').report_action(self)


class HRResignationLines(models.Model):
    """ Employee Resignation Lines """
    _name = 'hr.resignation.line'
    _description = 'hr.resignation.line'

    resignation_id = fields.Many2one('hr.resignation')
    description = fields.Char(string='Description')
    type = fields.Selection(
        [('leave_sal', 'Leave salary'), ('pending_off', 'Pending Off'), ('pending_sal', 'Pending Salary'),
         ('gratuity','Indemnity/Gratuity')],
        string='Type')
    amount = fields.Float(string='Amount')
