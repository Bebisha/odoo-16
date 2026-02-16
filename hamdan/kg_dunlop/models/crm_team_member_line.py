from datetime import date

from odoo import fields, models,api
from odoo.exceptions import ValidationError


class CrmTeamMemberLine(models.Model):
    _name = 'crm.team.member.line'

    sales_person_line_id = fields.Many2one('crm.team.member', string='Sales Person')
    year = fields.Selection(
        selection='_get_years_options',
        string='Year', required=True
    )
    month = fields.Selection([
        ('1', 'January'),
        ('2', 'February'),
        ('3', 'March'),
        ('4', 'April'),
        ('5', 'May'),
        ('6', 'June'),
        ('7', 'July'),
        ('8', 'August'),
        ('9', 'September'),
        ('10', 'October'),
        ('11', 'November'),
        ('12', 'December')], string='Month', required=True, default=str(date.today().month))
    monthly_target = fields.Integer(string="Monthly Target", required=True)
    monthly_collection_target = fields.Integer(string="Monthly Collection Target", required=True)

    def _get_years_options(self):
        options = []
        current_year = fields.Date.today().year
        for year in range(current_year - 4, current_year + 100):
            option = (str(year), str(year))
            options.append(option)
        return options

    @api.constrains('year')
    def _check_unique_year(self):
        for record in self:
            domain = [('year', '=', record.year),
                      ('sales_person_line_id.company_id', '=', record.sales_person_line_id.company_id.id),
                      ('id', '!=', record.id)]
            if self.search_count(domain) > 0:
                raise ValidationError('Year must be unique. Please select a different year.')

    @api.constrains('year', 'month', 'monthly_target', 'monthly_collection_target')
    def _check_fields(self):
        for record in self:
            if not record.year or not record.month or not record.monthly_target or not record.monthly_collection_target:
                raise ValidationError(
                    'All fields (Year, Month, Monthly Target, Monthly Collection Target) are mandatory.')






