# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class BudgetWizard(models.TransientModel):
    _name = "budget.wizard"

    end_date = fields.Date(string="End Date", default=lambda self: fields.Date.today())
    organization_id = fields.Many2one('res.company', string="Organization")

    def print_pdf_report_budget(self):
        end_date = self.end_date
        end_date_year = self.end_date.strftime('%Y')
        organization = self.organization_id
        currency = organization.currency_id
        first_day_of_month = end_date.replace(day=1)
        first_day_of_current_year = end_date.replace(month=1, day=1)
        budget = self.env['crossovered.budget'].search([('company_id', '=', organization.id), ('state','=','validate')])
        if not budget:
            raise ValidationError('There is no validated budget.')
        data = {
            'form': self.read()[0],
            'end_date_year': end_date_year,
            'currency': currency.name,
            'budget_list': [],
        }
        for rec in budget:
            for i in rec.crossovered_budget_line:
                # if first_day_of_month <= i.paid_date <= end_date:
                general_budget = i.general_budget_id
                amount = i.practical_amount
                budget_amount = i.planned_amount

                for j in general_budget.account_ids:
                    account_name = j.name
                    acct_type = j.account_type
                    budget = {
                        'acct_type': account_name,
                        'amount': amount,
                        'budget_amount': budget_amount

                    }
                    data['budget_list'].append(budget)

        return self.env.ref('kg_reports.action_print_budget').report_action(self, data=data)
