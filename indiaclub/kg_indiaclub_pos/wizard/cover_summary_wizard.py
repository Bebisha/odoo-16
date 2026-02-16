from datetime import date, datetime, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class CoverSummaryWizard(models.TransientModel):
    _name = 'cover.summary.wizard'
    _description = 'Cover Summary Report Wizard'

    date = fields.Date(string="Date", default=fields.Date.today())
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    # outlet_ids = fields.Many2many('pos.session', string='Outletsssss')
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(CoverSummaryWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def cover_summary_report_button(self):
        if self.date > date.today():
            raise ValidationError(_('No records found'))
        late_night = []
        breakfast = []
        lunch = []
        dinner = []
        sub_total = []
        total = []
        session_list = []
        total_cover_today = 0
        total_cover_mtd = 0
        total_cover_ytd = 0
        total_sales_today = 0
        total_sales_mtd = 0
        total_sales_ytd = 0

        today = self.date
        month = self.date.replace(day=1)
        year = datetime(self.date.year, 1, 1).date()

        for outlet in self.outlet_ids:
            guest_count_today_ln = 0
            sales_today_ln = 0
            guest_count_today_b = 0
            sales_today_b = 0
            guest_count_today_l = 0
            sales_today_l = 0
            guest_count_today_d = 0
            sales_today_d = 0
            guest_count_mtd_ln = 0
            sales_mtd_ln = 0
            guest_count_ytd_ln = 0
            sales_ytd_ln = 0
            guest_count_mtd_b = 0
            sales_mtd_b = 0
            guest_count_ytd_b = 0
            sales_ytd_b = 0
            guest_count_mtd_l = 0
            sales_mtd_l = 0
            guest_count_ytd_l = 0
            sales_ytd_l = 0
            guest_count_mtd_d = 0
            sales_mtd_d = 0
            guest_count_ytd_d = 0
            sales_ytd_d = 0
            guest_count_today = 0
            guest_count_mtd = 0
            guest_count_ytd = 0
            sales_today = 0
            sales_mtd = 0
            sales_ytd = 0
            session = self.env['pos.session'].search(
                [('config_id', '=', outlet.id)])
            orders = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                   ('config_id', '=', session.config_id.id)])
            if outlet.name not in session_list:
                session_list.append(outlet.name)
            for order in orders:
                order_date = order.date_order
                adjusted_datetime = order_date + timedelta(hours=5, minutes=30)
                time_order = adjusted_datetime.time().strftime('%H:%M:%S')
                if order.date_order.date() == today and "00:00:00" <= time_order <= "06:59:59":
                    if order.amount_total > 0:
                        guest_count_today_ln += order.customer_count
                    sales_today_ln += order.amount_total
                if order.date_order.date() >= month and "00:00:00" <= time_order <= "06:59:59":
                    if order.amount_total > 0:
                        guest_count_mtd_ln += order.customer_count
                    sales_mtd_ln += order.amount_total
                if order.date_order.date() >= year and "00:00:00" <= time_order <= "06:59:59":
                    if order.amount_total > 0:
                        guest_count_ytd_ln += order.customer_count
                    sales_ytd_ln += order.amount_total
                if order.date_order.date() == today and "07:00:00" <= time_order <= "12:00:59":
                    if order.amount_total > 0:
                        guest_count_today_b += order.customer_count
                    sales_today_b += order.amount_total
                if order.date_order.date() >= month and "07:00:00" <= time_order <= "12:00:59":
                    if order.amount_total > 0:
                        guest_count_mtd_b += order.customer_count
                    sales_mtd_b += order.amount_total
                if order.date_order.date() >= year and "07:00:00" <= time_order <= "12:00:59":
                    if order.amount_total > 0:
                        guest_count_ytd_b += order.customer_count
                    sales_ytd_b += order.amount_total
                if order.date_order.date() == today and "12:01:00" <= time_order <= "18:00:59":
                    if order.amount_total > 0:
                        guest_count_today_l += order.customer_count
                    sales_today_l += order.amount_total
                if order.date_order.date() >= month and "12:01:00" <= time_order <= "18:00:59":
                    if order.amount_total > 0:
                        guest_count_mtd_l += order.customer_count
                    sales_mtd_l += order.amount_total
                if order.date_order.date() >= year and "12:01:00" <= time_order <= "18:00:59":
                    if order.amount_total > 0:
                        guest_count_ytd_l += order.customer_count
                    sales_ytd_l += order.amount_total
                if order.date_order.date() == today and "18:01:00" <= time_order <= "23:59:59":
                    if order.amount_total > 0:
                        guest_count_today_d += order.customer_count
                    sales_today_d += order.amount_total
                if order.date_order.date() >= month and "18:01:00" <= time_order <= "23:59:59":
                    if order.amount_total > 0:
                        guest_count_mtd_d += order.customer_count
                    sales_mtd_d += order.amount_total
                if order.date_order.date() >= year and "18:01:00" <= time_order <= "23:59:59":
                    if order.amount_total > 0:
                        guest_count_ytd_d += order.customer_count
                    sales_ytd_d += order.amount_total
            guest_count_today += guest_count_today_ln+guest_count_today_b+guest_count_today_l+guest_count_today_d
            guest_count_mtd += guest_count_mtd_ln+guest_count_mtd_b+guest_count_mtd_l+guest_count_mtd_d
            guest_count_ytd += guest_count_ytd_ln+guest_count_ytd_b+guest_count_ytd_l+guest_count_ytd_d
            sales_today += sales_today_ln+sales_today_b+sales_today_l+sales_today_d
            sales_mtd += sales_mtd_ln+sales_mtd_b+sales_mtd_l+sales_mtd_d
            sales_ytd += sales_ytd_ln+sales_ytd_b+sales_ytd_l+sales_ytd_d
            total_cover_today += guest_count_today
            total_cover_mtd += guest_count_mtd
            total_cover_ytd += guest_count_ytd
            total_sales_today += sales_today
            total_sales_mtd += sales_mtd
            total_sales_ytd += sales_ytd
            late = {
                'name': 'LATE NIGHT',
                'outlet_name': outlet.name,
                'guest_count_today_ln': guest_count_today_ln,
                'sales_today_ln': sales_today_ln,
                'guest_count_mtd_ln': guest_count_mtd_ln,
                'sales_mtd_ln': sales_mtd_ln,
                'guest_count_ytd_ln': guest_count_ytd_ln,
                'sales_ytd_ln': sales_ytd_ln,
            }
            breakf = {
                'name': 'BREAKFAST',
                'outlet_name': outlet.name,
                'guest_count_today_b': guest_count_today_b,
                'sales_today_b': sales_today_b,
                'guest_count_mtd_b': guest_count_mtd_b,
                'sales_mtd_b': sales_mtd_b,
                'guest_count_ytd_b': guest_count_ytd_b,
                'sales_ytd_b': sales_ytd_b,
            }
            lun = {
                'name': 'LUNCH',
                'outlet_name': outlet.name,
                'guest_count_today_l': guest_count_today_l,
                'sales_today_l': sales_today_l,
                'guest_count_mtd_l': guest_count_mtd_l,
                'sales_mtd_l': sales_mtd_l,
                'guest_count_ytd_l': guest_count_ytd_l,
                'sales_ytd_l': sales_ytd_l,
            }
            din = {
                'name': 'DINNER',
                'outlet_name': outlet.name,
                'guest_count_today_d': guest_count_today_d,
                'sales_today_d': sales_today_d,
                'guest_count_mtd_d': guest_count_mtd_d,
                'sales_mtd_d': sales_mtd_d,
                'guest_count_ytd_d': guest_count_ytd_d,
                'sales_ytd_d': sales_ytd_d,
            }
            sub_tot = {
                'name': 'TOTAL',
                'outlet_name': outlet.name,
                'guest_count_today': guest_count_today,
                'guest_count_mtd': guest_count_mtd,
                'guest_count_ytd': guest_count_ytd,
                'sales_today': sales_today,
                'sales_mtd': sales_mtd,
                'sales_ytd': sales_ytd,
            }
            late_night.append(late)
            breakfast.append(breakf)
            lunch.append(lun)
            dinner.append(din)
            sub_total.append(sub_tot)
        tot = {
            'total_cover_today': total_cover_today,
            'total_cover_mtd': total_cover_mtd,
            'total_cover_ytd': total_cover_ytd,
            'total_sales_today': total_sales_today,
            'total_sales_mtd': total_sales_mtd,
            'total_sales_ytd': total_sales_ytd,
        }
        total.append(tot)
        data = {
            'company_id': self.company_id.name,
            'date': self.date.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'session_list': session_list,
            'late_night': late_night,
            'breakfast': breakfast,
            'lunch': lunch,
            'dinner': dinner,
            'sub_total': sub_total,
            'total': total,
        }
        return self.env.ref('kg_indiaclub_pos.action_report_cover_summary').with_context(
            landscape=True).report_action(self, data=data)
