# -*- coding: utf-8 -*-
import calendar
from datetime import datetime

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class OriginWise(models.TransientModel):
    _name = "origin.wise.wizard"

    @api.model
    def year_selection(self):
        year = 2020
        year_list = []
        while year != 3000:
            year_list.append((str(year), str(year)))
            year += 1
        return year_list

    year = fields.Selection(year_selection, string="Year", default=str(datetime.now().year))
    start_month = fields.Selection([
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
        ('12', 'December')], string='Start Month', required=True, default=str(datetime.now().month))
    end_month = fields.Selection([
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
        ('12', 'December')], string='End Month', required=True, default=str(datetime.now().month))
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, readonly=True)

    # date_from = fields.Date("Date From")
    # date_to = fields.Date("Date To")

    @api.onchange('start_month', 'end_month')
    def onchange_date(self):
        if (self.start_month and self.end_month) and (int(self.start_month) > int(self.end_month)):
            raise ValidationError("Choose a valid period")

    def print_origin_wise_pdf(self):
        product_product = self.env['product.product']
        product_template = self.env['product.template']

        start = int(self.start_month)
        end = int(self.end_month)
        year = int(self.year)
        start_month_abbr = calendar.month_abbr[start]
        end_month_abbr = calendar.month_abbr[end]
        months = []

        for month in range(start, end + 1):
            month_abbr = calendar.month_abbr[month]
            months.append((month, month_abbr, year))
        origin = product_product.read_group([('company_id', 'in', [False, self.company_id.id])], fields=['origin_id'],
                                            groupby=['origin_id'])
        month_sale_purchase = {}
        list_monthly_data = []
        month_total = {}
        list_month_total = []
        for org in origin:
            if org.get('origin_id'):
                country_id = org.get('origin_id')[0]
                #
                origin_id = self.env['res.country'].browse(country_id)
                origin_purchase_sale_data = {
                    'origin': origin_id.name,
                    'months': {},
                }
                for month in months:
                    monthly_sale_qty = 0
                    monthly_sale_value = 0
                    monthly_purchase_qty = 0
                    monthly_purchase_value = 0
                    month_sale_purchase.update({
                        list(month)[0]:
                            {
                                'monthly_purchase_qty': 0,
                                'monthly_purchase_value': 0.00,
                                'monthly_sale_qty': 0,
                                'monthly_sale_value': 0.00,
                            }
                    })
                    for product_temp in product_template.search(
                            [('company_id', 'in', [False, self.company_id.id]), ('origin_id', '=', origin_id.id)]):
                        sale_order = self.env['sale.order.line'].search(
                            [('company_id', '=', self.company_id.id), ('product_template_id', '=', product_temp.id)])
                        for sale in sale_order:
                            if sale['order_id']['state'] in ['sale', 'done']:
                                if (sale['order_id']['date_order'].month == list(month)[0]) and (
                                        sale['order_id']['date_order'].year == list(month)[2]):
                                    monthly_sale_qty += sale.product_uom_qty
                                    monthly_sale_value += sale.product_uom_qty * sale.price_unit
                                    if monthly_purchase_value != 0.00:
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': "{:.2f}".format(monthly_purchase_value),
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': "{:.2f}".format(monthly_sale_value),
                                                }
                                        })
                                    else:
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': monthly_purchase_value,
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': "{:.2f}".format(monthly_sale_value),
                                                }
                                        })
                    for product in product_product.search([('origin_id', '=', origin_id.id)]):
                        purchase_order = self.env['purchase.order.line'].search(
                            [('company_id', '=', self.company_id.id), ('product_id', '=', product.id)])
                        for purchase in purchase_order:
                            if purchase['order_id']['state'] in ['purchase', 'done']:
                                if (purchase['order_id']['date_approve'].month == list(month)[0]) and (
                                        purchase['order_id']['date_approve'].year == list(month)[2]):
                                    monthly_purchase_qty += purchase.product_qty
                                    monthly_purchase_value += purchase.product_qty * purchase.price_unit
                                    if (monthly_sale_value != 0.00) and (monthly_purchase_value != 0.00):
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': "{:.2f}".format(monthly_purchase_value),
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': "{:.2f}".format(monthly_sale_value),
                                                }
                                        })
                                    elif (monthly_sale_value == 0.00) and (monthly_purchase_value != 0.00):
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': "{:.2f}".format(monthly_purchase_value),
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': monthly_sale_value,
                                                }
                                        })
                                    elif (monthly_sale_value != 0.00) and (monthly_purchase_value == 0.00):
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': "{:.2f}".format(monthly_purchase_value),
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': monthly_sale_value,
                                                }
                                        })
                                    else:
                                        month_sale_purchase.update({
                                            list(month)[0]:
                                                {

                                                    'monthly_purchase_qty': monthly_purchase_qty,
                                                    'monthly_purchase_value': monthly_purchase_value,
                                                    'monthly_sale_qty': monthly_sale_qty,
                                                    'monthly_sale_value': monthly_sale_value,
                                                }
                                        })
                    if list(month)[0] not in month_sale_purchase:
                        month_sale_purchase.update({
                            list(month)[0]: {

                                'monthly_purchase_qty': monthly_purchase_qty,
                                'monthly_purchase_value': monthly_purchase_value,
                                'monthly_sale_qty': monthly_sale_qty,
                                'monthly_sale_value': monthly_sale_value,
                            },

                        })
                    origin_purchase_sale_data['months'].update(month_sale_purchase)
                list_monthly_data.append(origin_purchase_sale_data)
        for mon in months:
            total_sale_qty = 0
            total_sale_value = 0
            total_purchase_qty = 0
            total_purchase_value = 0

            for data in list_monthly_data:
                for i in data['months']:
                    if list(mon)[0] == i:
                        total_sale_qty += data['months'][i]['monthly_sale_qty']
                        total_sale_value += float(data['months'][i]['monthly_sale_value'])
                        total_purchase_qty += data['months'][i]['monthly_purchase_qty']
                        total_purchase_value += float(data['months'][i]['monthly_purchase_value'])
                        if (total_purchase_value != 0.00) and (total_sale_value != 0.00):
                            month_total.update({
                                list(mon)[0]: {

                                    'total_purchase_qty': total_purchase_qty,
                                    'total_purchase_value': "{:.2f}".format(total_purchase_value),
                                    'total_sale_qty': total_sale_qty,
                                    'total_sale_value': "{:.2f}".format(total_sale_value),
                                }
                            })
                        elif (total_purchase_value == 0.00) and (total_sale_value != 0.00):
                            month_total.update({
                                list(mon)[0]: {

                                    'total_purchase_qty': total_purchase_qty,
                                    'total_purchase_value': total_purchase_value,
                                    'total_sale_qty': total_sale_qty,
                                    'total_sale_value': "{:.2f}".format(total_sale_value),
                                }
                            })
                        elif (total_purchase_value != 0.00) and (total_sale_value == 0.00):
                            month_total.update({
                                list(mon)[0]: {

                                    'total_purchase_qty': total_purchase_qty,
                                    'total_purchase_value': "{:.2f}".format(total_purchase_value),
                                    'total_sale_qty': total_sale_qty,
                                    'total_sale_value': total_sale_value,
                                }
                            })
                        elif (total_purchase_value == 0.00) and (total_sale_value == 0.00):
                            month_total.update({
                                list(mon)[0]: {

                                    'total_purchase_qty': total_purchase_qty,
                                    'total_purchase_value': total_purchase_value,
                                    'total_sale_qty': total_sale_qty,
                                    'total_sale_value': total_sale_value,
                                }
                            })

        list_month_total.append(month_total)
        data = {
            'form': self.read()[0],
            'list_monthly_data': list_monthly_data,
            'list_month_total': list_month_total,
            'months': months,
            'start_month_abbr': start_month_abbr,
            'end_month_abbr': end_month_abbr,
            'currency': self.env.company.currency_id.name
        }
        return self.env.ref('kg_dunlop.action_print_origin_wise_sale_purchase_report').report_action(self, data=data)
