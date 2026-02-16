from datetime import date

from odoo import fields, models, api
from odoo.exceptions import ValidationError


class ResBranchLine(models.Model):
    _name = 'res.branch.line'

    branch_line_id = fields.Many2one('res.branch', string='Branch')
    year = fields.Selection(
        selection='_get_year_options',
        string='Year', required=True
    )
    target = fields.Integer(string="Target", required=True)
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

    def _get_year_options(self):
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
                      ('branch_line_id.company_id', '=', record.branch_line_id.company_id.id),
                      ('branch_line_id.name', '=', record.branch_line_id.name),
                      ('id', '!=', record.id)]
            if self.search_count(domain) > 0:
                raise ValidationError('Year must be unique within the same branch. Please select a different year.')

    @api.constrains('year', 'month', 'target')
    def _check_fields(self):
        for record in self:
            if not record.year or not record.month or not record.target:
                raise ValidationError(
                    'All fields (Year, Month,Target) are mandatory.')
