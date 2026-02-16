from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class VoidReportWizard(models.TransientModel):
    _name = 'void.report.wizard'
    _description = 'Void Report Wizard'

    date_from = fields.Date(string="Date From", default=fields.Date.today())
    date_to = fields.Date(string="Date To", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(VoidReportWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def void_report_button(self):
        vals = []
        session_list=[]
        session_totals = {}
        overall_sum = 0.0
        if self.date_from > date.today():
            raise ValidationError(_('No records found'))
        if self.date_from > self.date_to:
            raise ValidationError(_('From date should be lesser than To date'))
        for sessions in self.outlet_ids:
            session = self.env['pos.session'].search(
                [('config_id', '=', sessions.id)])
            orders = self.env['pos.order'].search([
                ('config_id', '=', session.config_id.id),
                ('state', 'in', ['cancel']),
                ('date_order', '>=', self.date_from),
                ('date_order', '<=', self.date_to),
            ])

            if sessions.name not in session_list:
                session_list.append(sessions.name)

            for order in orders:
                product_details_list = []

                for line in order.lines:
                    product_details = {
                        'item': line.product_id.display_name,
                        'quantity': line.qty,
                        'price_unit': line.price_subtotal,
                    }
                    product_details_list.append(product_details)
                    if sessions.name not in session_totals:
                        session_totals[sessions.name] = line.price_subtotal
                    else:
                        session_totals[sessions.name] += line.price_subtotal
                    overall_sum = sum(session_totals.values())

                vals.append({
                    'session': sessions.name,
                    'check': order.name,
                    'cashier':order.user_id.name,
                    'table':order.table_id.name,
                    'receipt':order.pos_reference,
                    'product_list': product_details_list,
                    'reason': order.return_ref,
                })

        data = {
            'company_id': self.company_id.name,
            'date_from': self.date_from.strftime('%d/%m/%Y'),
            'date_to': self.date_to.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'session_list': session_list,
            'values': vals,
            'session_totals': session_totals,
            'overall_sum':overall_sum,

        }
        return self.env.ref('kg_indiaclub_pos.action_report_void').with_context(
            landscape=True).report_action(self, data=data)
