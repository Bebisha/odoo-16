from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta


class CheckSummaryWizard(models.TransientModel):
    _name = 'check.summary.wizard'
    _description = 'Non Chargeable Check Summary Report Wizard'

    date = fields.Date(string="Date", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(CheckSummaryWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def check_summary_report_button(self):
        if self.date > date.today():
            raise ValidationError(_('No records found'))
        values = []
        month = self.date.replace(day=1)
        year = datetime(self.date.year, 1, 1).date()
        month_last_year = month - relativedelta(years=1)
        year_last_year = year - relativedelta(years=1)
        dept = self.env['hr.department'].search([])
        budget_list = self.env['crossovered.budget'].search(
            [('crossovered_budget_line.general_budget_id.name', 'in', (
                'accounts complementary sale', 'administration complementary sale', 'f&b complementary sale',
                'it complementary sale', 'sales complementary sale'))])
        budget_acc = 0
        budget_adm = 0
        budget_fb = 0
        budget_it = 0
        budget_sal = 0
        budget = 0
        for i in budget_list.crossovered_budget_line:
            if i.general_budget_id.name == 'accounts complementary sale':
                budget_acc += i.planned_amount
            elif i.general_budget_id.name == 'administration complementary sale':
                budget_adm += i.planned_amount
            elif i.general_budget_id.name == 'f&b complementary sale':
                budget_fb += i.planned_amount
            elif i.general_budget_id.name == 'it complementary sale':
                budget_it += i.planned_amount
            elif i.general_budget_id.name == 'sales complementary sale':
                budget_sal += i.planned_amount
        for dep in dept:
            lyear_mtd = 0
            food_mtd = 0
            beverage_mtd = 0
            tobacco_mtd = 0
            lyear_ytd = 0
            food_ytd = 0
            beverage_ytd = 0
            tobacco_ytd = 0
            tot_mtd = 0
            tot_ytd = 0
            for outlet in self.outlet_ids:
                session = self.env['pos.session'].search(
                    [('config_id', '=', outlet.id)])
                orders = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                       ('config_id', '=', session.config_id.id)])
                for order in orders:
                    if order.amount_total == 0.0 and order.user_id.department_id.name == dep.name:
                        for line in order.lines:
                            if order.date_order.date() >= month:
                                if line.product_id.categ_id.parent_id.name == 'FOOD':
                                    food_mtd += (line.product_id.list_price * line.qty)
                                elif line.product_id.categ_id.parent_id.name == 'BEVERAGE':
                                    beverage_mtd += (line.product_id.list_price * line.qty)
                                elif line.product_id.categ_id.parent_id.name == 'TOBACCO':
                                    tobacco_mtd += (line.product_id.list_price * line.qty)
                            if order.date_order.date() >= year:
                                if line.product_id.categ_id.parent_id.name == 'FOOD':
                                    food_ytd += (line.product_id.list_price * line.qty)
                                elif line.product_id.categ_id.parent_id.name == 'BEVERAGE':
                                    beverage_ytd += (line.product_id.list_price * line.qty)
                                elif line.product_id.categ_id.parent_id.name == 'TOBACCO':
                                    tobacco_ytd += (line.product_id.list_price * line.qty)
                            if year > order.date_order.date() >= month_last_year:
                                lyear_mtd += (line.product_id.list_price * line.qty)
                            if year > order.date_order.date() >= year_last_year:
                                lyear_ytd += (line.product_id.list_price * line.qty)
            tot_mtd += food_mtd + beverage_mtd + tobacco_mtd
            tot_ytd += food_ytd + beverage_ytd + tobacco_ytd
            if dep.name == 'Accounts':
                budget = budget_acc
            elif dep.name == 'Administration':
                budget = budget_adm
            elif dep.name == 'F&B':
                budget = budget_fb
            elif dep.name == 'IT':
                budget = budget_it
            elif dep.name == 'Sales':
                budget = budget_sal

            variance_mtd = budget - tot_mtd
            variance_ytd = budget - tot_ytd
            vals = {
                'dept_name': dep.name,
                'lyear_mtd': lyear_mtd,
                'food_mtd': food_mtd,
                'beverage_mtd': beverage_mtd,
                'tobacco_mtd': tobacco_mtd,
                'budget_mtd': budget,
                'variance_mtd': variance_mtd,
                'lyear_ytd': lyear_ytd,
                'food_ytd': food_ytd,
                'beverage_ytd': beverage_ytd,
                'tobacco_ytd': tobacco_ytd,
                'budget_ytd': budget,
                'variance_ytd': variance_ytd,
            }
            values.append(vals)
        data = {
            'company_id': self.company_id.name,
            'date': self.date.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'values': values,
        }

        return self.env.ref('kg_indiaclub_pos.action_report_check_summary').with_context(
            landscape=True).report_action(self, data=data)
