from datetime import datetime, date, timedelta
from odoo import models, fields, api, _
from odoo.exceptions import Warning
from odoo.tools.translate import _
from odoo.exceptions import ValidationError


class ManpowerRequest(models.Model):
    _name = 'manpower.request'
    _description = 'Manpower Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _translate = True

    name = fields.Char('Name')
    req_by = fields.Many2one('res.users', 'Requested by', default=lambda self: self.env.user)
    appr_by = fields.Many2one('res.users', 'Approved/Cancelled by')
    dep_id = fields.Many2one('hr.department', 'Department')
    state = fields.Selection([('draft', 'Draft'), ('approve', 'Approved'), ('cancel', 'Cancel')], default='draft')
    total_vaccancies = fields.Integer('Total Vaccancies', compute='comp_total_vaccancies')
    vaccancies = fields.One2many('hr.vaccancies', 'manpower_id', 'Vaccancies')

    def approve(self):
        for record in self:
            for vacancy in record.vaccancies:
                job = self.env['hr.job'].search(
                    [('id', '=', vacancy.job_id.id), ('department_id', '=', record.dep_id.id)])
                if not job:
                    self.env['hr.job'].create({
                        'name': vacancy.job_id.name,
                        'department_id': record.dep_id.id,
                        'no_of_recruitment': vacancy.vaccancy,
                    })
                else:
                    job.write({
                        'no_of_recruitment': vacancy.vaccancy,
                    })
        record.state = 'approve'
        record.appr_by = self.env.user.id

    def cancel(self):
        for record in self:
            record.state = 'cancel'
            record.appr_by = self.env.user.id

    @api.depends('vaccancies')
    def comp_total_vaccancies(self):
        for record in self:
            vacc = 0
            for line in record.vaccancies:
                if line.vaccancy == 0:
                    raise ValidationError("Vaccancy cannot be 0!")
                vacc += line.vaccancy
            record.total_vaccancies = vacc

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('manpower.request') or _('New')
        return super(ManpowerRequest, self).create(vals_list)


class Vacancies(models.Model):
    _name = 'hr.vaccancies'
    _description = 'Vacancies'
    _translate = True

    name = fields.Char('Name')
    job_id = fields.Many2one('hr.job', 'Job')

    vaccancy = fields.Integer('Vaccancies')
    prop_salary = fields.Float('Proposed Salary', compute='comp_prop_salary')

    total_prop_salary = fields.Float('Total', compute='comp_total_prop_salary')
    manpower_id = fields.Many2one('manpower.request', 'Manpower')
    salarysplit_lines = fields.One2many('hr.salary.split', 'vaccancy_id', 'Salary Split Lines')

    @api.depends('salarysplit_lines')
    def comp_prop_salary(self):
        for record in self:
            tot = 0
            for line in record.salarysplit_lines:
                if line.rule_id.category_id.name == 'Deduction':
                    tot -= line.amount
                else:
                    tot += line.amount

            record.prop_salary = tot

    @api.depends('vaccancy', 'prop_salary')
    def comp_total_prop_salary(self):
        for record in self:
            record.total_prop_salary = record.prop_salary * record.vaccancy


class SalarySplit(models.Model):
    _name = 'hr.salary.split'
    _description = 'Salary Split'

    rule_id = fields.Many2one('hr.salary.rule', 'Rule')
    amount = fields.Float('Amount')
    vaccancy_id = fields.Many2one('hr.vaccancies', 'Vaccancy')
