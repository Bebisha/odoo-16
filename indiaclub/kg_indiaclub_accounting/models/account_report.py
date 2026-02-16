from odoo import models, fields, api
from dateutil.relativedelta import relativedelta


class KGAccountReportExpression(models.Model):
    _inherit = "account.report.expression"

    date_scope = fields.Selection(
        string="Date Scope",
        selection=[
            ('from_beginning', 'From the very start'),
            ('from_fiscalyear', 'From the start of the fiscal year'),
            ('to_beginning_of_fiscalyear', 'At the beginning of the fiscal year'),
            ('to_beginning_of_period', 'At the beginning of the period'),
            ('normal', 'According to each type of account'),
            ('strict_range', 'Strictly on the given dates'),
            ('previous_tax_period', "From previous tax period"),
            ('last_year_ytd', "Last Year")
        ],
        required=True,
        default='strict_range',
    )

    class KGAccountReport(models.Model):
        _inherit = "account.report"

        def _get_date_bounds_info(self, options, date_scope):
            # Default values (the ones from 'strict_range')
            date_to = options['date']['date_to']
            date_from = options['date']['date_from'] if options['date']['mode'] == 'range' else None
            allow_include_initial_balance = False

            if date_scope == 'normal':
                allow_include_initial_balance = True

            elif date_scope == 'from_beginning':
                date_from = None

            elif date_scope == 'to_beginning_of_period':
                date_tmp = fields.Date.from_string(date_from or date_to) - relativedelta(days=1)
                date_to = date_tmp.strftime('%Y-%m-%d')
                date_from = None

            elif date_scope == 'from_fiscalyear':
                date_tmp = fields.Date.from_string(date_to)
                date_tmp = self.env.company.compute_fiscalyear_dates(date_tmp)['date_from']
                date_from = date_tmp.strftime('%Y-%m-%d')

            elif date_scope == 'to_beginning_of_fiscalyear':
                date_tmp = fields.Date.from_string(date_to)
                date_tmp = self.env.company.compute_fiscalyear_dates(date_tmp)['date_from'] - relativedelta(days=1)
                date_to = date_tmp.strftime('%Y-%m-%d')
                date_from = None

            elif date_scope == 'previous_tax_period':
                eve_of_date_from = fields.Date.from_string(options['date']['date_from']) - relativedelta(days=1)
                date_from, date_to = self.env.company._get_tax_closing_period_boundaries(eve_of_date_from)

            elif date_scope == 'last_year_ytd':
                today = fields.Date.today()
                date_tmp = fields.Date.from_string(today) - relativedelta(days=365)
                date_to = date_tmp.strftime('%Y-%m-%d')
                date_tmp1 = fields.Date.from_string(date_from) - relativedelta(days=365, month=1)
                date_from = date_tmp1.strftime('%Y-%m-%d')

            return date_from, date_to, allow_include_initial_balance

            return super(KGAccountReport, self)._get_date_bounds_info()