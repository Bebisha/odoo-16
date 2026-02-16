from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class NCCheckDetailsWizard(models.TransientModel):
    _name = 'check.details.wizard'
    _description = 'Non Chargeable Check Details Report Wizard'

    date_to = fields.Date(string="Date To", default=fields.Date.today())
    date_from = fields.Date(string="Date From", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    outlet_ids = fields.Many2many('pos.config', string='Outlet')
    department_id = fields.Many2one('hr.department')

    def default_get(self, fields):
        res = super(NCCheckDetailsWizard, self).default_get(fields)
        res['department_id'] = self.env.user.department_id.id if self.env.user.department_id else False
        sessions = self.env['pos.config'].search([])
        res['outlet_ids'] = [(6, 0, sessions.ids)]
        return res

    def check_details_report_button(self):
        if self.date_from > date.today():
            raise ValidationError(_('No records found'))
        values = []
        gtotal = []
        food_total = 0
        beverage_total = 0
        tobacco_total = 0
        others_total = 0
        grand_total = 0
        for outlet in self.outlet_ids:
            food = 0
            beverage = 0
            tobacco = 0
            others = 0
            session = self.env['pos.session'].search(
                [('config_id', '=', outlet.id)])
            orders = self.env['pos.order'].search([('state', 'in', ['paid', 'invoiced', 'done']),
                                                   ('config_id', '=', session.config_id.id)])
            for order in orders:
                if self.date_to <= order.date_order.date() >= self.date_from:
                    if order.amount_total == 0.0:
                        for line in order.lines:
                            if line.product_id.pos_categ_id.name == 'FOOD':
                                food += (line.product_id.list_price * line.qty)
                            elif line.product_id.pos_categ_id.name == 'BEVERAGE':
                                beverage += (line.product_id.list_price * line.qty)
                            elif line.product_id.pos_categ_id.name == 'TOBACCO':
                                tobacco += (line.product_id.list_price * line.qty)
                            else:
                                others += (line.product_id.list_price * line.qty)
            total = food+beverage+tobacco+others
            food_total += food
            beverage_total += beverage
            tobacco_total += tobacco
            others_total += others
            grand_total += total
            vals = {
                'outlet_name': outlet.name,
                'food': food,
                'beverage': beverage,
                'tobacco': tobacco,
                'others': others,
                'total': total,
            }
            values.append(vals)
        tot = {
            'food_total': food_total,
            'beverage_total': beverage_total,
            'tobacco_total': tobacco_total,
            'others_total': others_total,
            'grand_total': grand_total,
        }
        gtotal.append(tot)

        data = {
            'company_id': self.company_id.name,
            'date_from': self.date_from.strftime('%d/%m/%Y'),
            'date_to': self.date_to.strftime('%d/%m/%Y'),
            'outlet_ids': ', '.join(self.outlet_ids.mapped('name')),
            'department_id': self.department_id.name,
            'values': values,
            'total': gtotal,
        }

        return self.env.ref('kg_indiaclub_pos.action_report_check_details').with_context(
            landscape=True).report_action(self, data=data)
