from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ChargeSummaryWizard(models.TransientModel):
    _name = 'charge.summary.wizard'
    _description = 'Charge Summary Report Wizard'

    date = fields.Date(string="Date", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(ChargeSummaryWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def charge_summary_report_button(self):
        if self.date > date.today():
            raise ValidationError(_('No records found'))
        values = []
        total = []
        charge_amount_today_tot = 0
        charge_amount_mtd_tot = 0
        charge_amount_ytd_tot = 0
        discount_today_tot = 0
        discount_mtd_tot = 0
        discount_ytd_tot = 0
        nett_today_tot = 0
        nett_mtd_tot = 0
        nett_ytd_tot = 0
        today = self.date
        month = self.date.replace(day=1)
        year = datetime(self.date.year, 1, 1).date()

        for outlet in self.outlet_ids:
            charge_amount_today = 0
            charge_amount_mtd = 0
            charge_amount_ytd = 0
            discount_today = 0
            discount_mtd = 0
            discount_ytd = 0
            session = self.env['pos.session'].search(
                [('config_id', '=', outlet.id)])
            orders = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                   ('config_id', '=', session.config_id.id)])

            for order in orders:
                for line in order.lines:
                    if order.date_order.date() == today:
                        if line.price_unit < 0:
                            discount_today += -line.price_subtotal_incl
                        discount_today += line.discount_amount
                        charge_amount_today += line.price_subtotal_incl
                    if order.date_order.date() >= month:
                        if line.price_unit < 0:
                            discount_mtd += -line.price_subtotal_incl
                        discount_mtd += line.discount_amount
                        charge_amount_mtd += line.price_subtotal_incl
                    if order.date_order.date() >= year:
                        if line.price_unit < 0:
                            discount_ytd += -line.price_subtotal_incl
                        discount_ytd += line.discount_amount
                        charge_amount_ytd += line.price_subtotal_incl
            nett_today = charge_amount_today - discount_today
            nett_mtd = charge_amount_mtd - discount_mtd
            nett_ytd = charge_amount_ytd - discount_ytd
            charge_amount_today_tot += charge_amount_today
            charge_amount_mtd_tot += charge_amount_mtd
            charge_amount_ytd_tot += charge_amount_ytd
            discount_today_tot += discount_today
            discount_mtd_tot += discount_mtd
            discount_ytd_tot += discount_ytd
            nett_today_tot += nett_today
            nett_mtd_tot += nett_mtd
            nett_ytd_tot += nett_ytd

            vals = {
                'outlet_name': outlet.name,
                'charge_amount_today': charge_amount_today,
                'discount_today': discount_today,
                'nett_today': nett_today,
                'charge_amount_mtd': charge_amount_mtd,
                'discount_mtd': discount_mtd,
                'nett_mtd': nett_mtd,
                'charge_amount_ytd': charge_amount_ytd,
                'discount_ytd': discount_ytd,
                'nett_ytd': nett_ytd,
            }
            values.append(vals)

        tot = {
            'charge_amount_today_tot': charge_amount_today_tot,
            'charge_amount_mtd_tot': charge_amount_mtd_tot,
            'charge_amount_ytd_tot': charge_amount_ytd_tot,
            'discount_today_tot': discount_today_tot,
            'discount_mtd_tot': discount_mtd_tot,
            'discount_ytd_tot': discount_ytd_tot,
            'nett_today_tot': nett_today_tot,
            'nett_mtd_tot': nett_mtd_tot,
            'nett_ytd_tot': nett_ytd_tot,
        }
        total.append(tot)

        data = {
            'company_id': self.company_id.name,
            'date': self.date.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'values': values,
            'total': total,
        }
        return self.env.ref('kg_indiaclub_pos.action_report_charge_summary').with_context(
            landscape=True).report_action(self, data=data)
