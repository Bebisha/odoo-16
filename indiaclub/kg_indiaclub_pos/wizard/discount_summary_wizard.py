import calendar
from datetime import date, datetime

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class DiscountSummaryWizard(models.TransientModel):
    _name = 'discount.summary.wizard'
    _description = 'Discount Summary Report Wizard'

    date_from = fields.Date(string="Date")
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_id = fields.Many2one('pos.session')
    outlet_ids = fields.Many2many('pos.session')
    session_ids = fields.Many2many('pos.config')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(DiscountSummaryWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['session_ids'] = [(6, 0, sessions.ids)]
        return res

    def button_discount_summary_report(self):
        if self.date_from > date.today():
            raise ValidationError(_('No records found'))
        vals = []
        total_pos_session_today = 0
        total_pos_session_month = 0
        total_pos_session_year = 0
        total_pos_session_amount_today = 0
        total_pos_session_amount_month = 0
        total_pos_session_amount_year = 0
        total_net_today = 0
        total_net_month = 0
        total_net_year = 0
        pos_dict = {}
        sessions = self.env['pos.session'].search([])
        today = self.date_from
        month = self.date_from.replace(day=1)
        year = datetime(self.date_from.year, 1, 1).date()

        for i in self.session_ids:

            session = self.env['pos.session'].search(
                [('config_id', '=', i.id)])
            pos_today = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                      ('config_id', '=', session.config_id.id)])
            # pos_today = session.search(
            #     [('config_id', '=', i.id)])

            if pos_today:
                pos_session_today = sum(
                    pos_today.lines.filtered(lambda x: x.order_id.date_order.date() == today).mapped('discount_amount'))
                pos_session_month = sum(pos_today.lines.filtered(
                    lambda x: x.order_id.date_order.date() >= month and x.order_id.date_order.date() <= today).mapped(
                    'discount_amount'))
                pos_session_year = sum(pos_today.lines.filtered(
                    lambda x: x.order_id.date_order.date() >= year and x.order_id.date_order.date() <= today).mapped(
                    'discount_amount'))

                pos_session_amount_today = sum(
                    pos_today.lines.filtered(lambda x: x.order_id.date_order.date() == today).mapped('total_amount'))
                pos_session_amount_month = sum(pos_today.lines.filtered(
                    lambda x: x.order_id.date_order.date() >= month and x.order_id.date_order.date() <= today).mapped(
                    'total_amount'))
                pos_session_amount_year = sum(pos_today.lines.filtered(
                    lambda x: x.order_id.date_order.date() >= year and x.order_id.date_order.date() <= today).mapped(
                    'total_amount'))

                total_pos_session_today += pos_session_today
                total_pos_session_month += pos_session_month
                total_pos_session_year += pos_session_year
                total_pos_session_amount_today += pos_session_amount_today
                total_pos_session_amount_month += pos_session_amount_month
                total_pos_session_amount_year += pos_session_amount_year

                net_today = pos_session_amount_today - pos_session_today
                net_month = pos_session_amount_month - pos_session_month
                net_year = pos_session_amount_year - pos_session_year

                total_net_today+=net_today
                total_net_month+=net_month
                total_net_year+=net_year

                vals.append({
                    'session': i.name,
                    'amount_today': pos_session_amount_today,
                    'amount_month': pos_session_amount_month,
                    'amount_year': pos_session_amount_year,
                    'discount_today': pos_session_today,
                    'discount_month': pos_session_month,
                    'discount_year': pos_session_year,
                    'net_amount_today': net_today,
                    'net_amount_month': net_month,
                    'net_amount_year': net_year,
                    'total_amount_today':total_pos_session_amount_today,
                    'total_amount_month':total_pos_session_amount_month,
                    'total_amount_year':total_pos_session_amount_year,
                    'total_discount_today':total_pos_session_today,
                    'total_discount_month':total_pos_session_month,
                    'total_discount_year':total_pos_session_year,
                    'total_net_amount_today':total_net_today,
                    'total_net_amount_month':total_net_month,
                    'total_net_amount_year':total_net_year


                })
                # pos_dict.update({'orders':pos.name})

        data = {
            'company_id': self.company_id.name,
            'date_from': self.date_from.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.session_ids.mapped('name')),
            'department_id': self.department_id.name,
            'values': vals
        }
        return self.env.ref('kg_indiaclub_pos.action_report_discount_summary').with_context(
            landscape=True).report_action(self, data=data)
