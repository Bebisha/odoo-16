from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SettlementSummaryWizard(models.TransientModel):
    _name = 'settlement.summary.wizard'
    _description = 'Settlement Summary Report Wizard'

    date = fields.Date(string="Date", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(SettlementSummaryWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def settlement_summary_report_button(self):
        if self.date > date.today():
            raise ValidationError(_('No records found'))
        values = []
        total = []
        charge_amount_today_tot = 0
        charge_amount_mtd_tot = 0
        charge_amount_ytd_tot = 0
        count_today_tot = 0
        count_mtd_tot = 0
        count_ytd_tot = 0
        session_list =[]
        today = self.date
        month = self.date.replace(day=1)
        year = datetime(self.date.year, 1, 1).date()

        for outlet in self.outlet_ids:
            charge_amount_today = 0
            charge_amount_mtd = 0
            charge_amount_ytd = 0
            count_today = 0
            count_mtd = 0
            count_ytd = 0
            session = self.env['pos.session'].search(
                [('config_id', '=', outlet.id)])
            orders = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                   ('config_id', '=', session.config_id.id)])
            if outlet.name not in session_list:
                session_list.append(outlet.name)
            for order in orders:
                if order.date_order.date() == today:
                    if order.amount_total > 0:
                        count_today += 1
                    charge_amount_today += order.amount_total
                if order.date_order.date() >= month:
                    if order.amount_total > 0:
                        count_mtd += 1
                    charge_amount_mtd += order.amount_total
                if order.date_order.date() >= year:
                    if order.amount_total > 0:
                        count_ytd += 1
                    charge_amount_ytd += order.amount_total
            charge_amount_today_tot += charge_amount_today
            charge_amount_mtd_tot += charge_amount_mtd
            charge_amount_ytd_tot += charge_amount_ytd
            count_today_tot += count_today
            count_mtd_tot += count_mtd
            count_ytd_tot += count_ytd

            vals = {
                'outlet_name': outlet.name,
                'count_today': count_today,
                'charge_amount_today': charge_amount_today,
                'count_mtd': count_mtd,
                'charge_amount_mtd': charge_amount_mtd,
                'count_ytd': count_ytd,
                'charge_amount_ytd': charge_amount_ytd,
            }
            values.append(vals)

        tot = {
            'charge_amount_today_tot': charge_amount_today_tot,
            'charge_amount_mtd_tot': charge_amount_mtd_tot,
            'charge_amount_ytd_tot': charge_amount_ytd_tot,
            'count_today_tot': count_today_tot,
            'count_mtd_tot': count_mtd_tot,
            'count_ytd_tot': count_ytd_tot,
        }
        total.append(tot)

        data = {
            'company_id': self.company_id.name,
            'date': self.date.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'session_list': session_list,
            'values': values,
            'total': total,
        }
        return self.env.ref('kg_indiaclub_pos.action_report_settlement_summary').with_context(
            landscape=True).report_action(self, data=data)