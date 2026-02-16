import calendar
import json

from odoo import models, fields, api
from collections import defaultdict
from datetime import datetime, timedelta
import random


class SaleOrder(models.Model):
    _inherit = 'sale.order'


    @api.model
    def fetch_sales_data(self):

        confirmed_orders = self.env['sale.order'].search([('state', '=', 'sale')])
        total_amount = sum(order.amount_total for order in confirmed_orders)

        return total_amount

    @api.model
    def get_top_five_customers(self):
        print('hggggggggggggggggg')
        # Search for confirmed sale orders
        orders = self.env['sale.order'].search([('state', '=', 'sale')])
        print(orders)


        customer_totals = {}


        for order in orders:
            if order.partner_id.id in customer_totals:
                customer_totals[order.partner_id.id] += order.amount_total
            else:
                customer_totals[order.partner_id.id] = order.amount_total

        sorted_customers = sorted(customer_totals.items(), key=lambda x: x[1], reverse=True)
        print(sorted_customers)

        top_five_customers = sorted_customers[:5]
        print(top_five_customers)


        customer_names = {}
        for customer_id, _ in top_five_customers:
            customer = self.env['res.partner'].browse(customer_id)
            customer_names[customer_id] = customer.name


        top_five_customers_formatted = [(customer_names[customer_id], amount) for customer_id, amount in
                                        top_five_customers]
        print(top_five_customers_formatted)

        return top_five_customers_formatted

    def get_top_five_customer(self):
        print('hggggggggggggggggg')
        domain = [('state', '=', 'sale')]
        orders = self.search(domain)


        customer_totals = defaultdict(float)
        for order in orders:
            customer_totals[order.partner_id.id] += order.amount_total


        sorted_customers = sorted(customer_totals.items(), key=lambda x: x[1], reverse=True)


        top_five_customers = sorted_customers[:5]

        return top_five_customers


    @api.model
    def create_purchase_orders(self):
        purchase_orders = self.env['purchase.order'].search([])
        purchase_order=[]
        for pur in purchase_orders:
            purchase_order.append({
                'id': pur.id,
                'name': pur.name,
                'state': pur.state,
                'amount_total': pur.amount_total,
                'user_id': pur.user_id.name,
                'partner_id': pur.partner_id.name,
                # 'birthday': pur.status,
                # 'job_id': purch_order.
            })
        print("hhhhhhh",purchase_order)
        return purchase_order

    @api.model
    def calculate_last_week_sales_amount(self):

        end_date = fields.Date.today()
        start_date = end_date - timedelta(days=7)


        last_week_sales_orders = self.search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', '=', 'sale')
        ])


        last_week_sales_amount = sum(order.amount_total for order in last_week_sales_orders)
        print("hhhhhhh", last_week_sales_amount)
        return last_week_sales_amount

    @api.model
    def calculate_last_month_sales_amount(self):

        end_date = fields.Date.today()
        start_date = end_date.replace(day=1) - timedelta(days=1)


        last_month_sales_orders = self.search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', '=', 'sale')
        ])


        last_month_sales_amount = sum(order.amount_total for order in last_month_sales_orders)
        print("last_month_sales_amount", last_month_sales_amount)
        return last_month_sales_amount

    @api.model
    def calculate_last_year_sales_amount(self):

        end_date = fields.Date.today()
        start_date = end_date.replace(year=end_date.year - 1)


        last_year_sales_orders = self.search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', '=', 'sale')
        ])

        # Calculate the total sales amount for last year
        last_year_sales_amount = sum(order.amount_total for order in last_year_sales_orders)
        print("last_year_sales_amount", last_year_sales_amount)
        return last_year_sales_amount

    @api.model
    def calculate_total_sales_amount(self):
        all_sales_orders = self.search([('state', '=', 'sale')])

        # Calculate the total sales amount
        total_sales_amount = sum(order.amount_total for order in all_sales_orders)
        print("total_sales_amount", total_sales_amount)
        return total_sales_amount

    @api.model
    def get_top_5_products(self):

        sale_orders = self.env['sale.order'].search([])
        product_totals = {}
        for order in sale_orders:
            for line in order.order_line:

                product_id = line.product_id
                print('product_id',product_id)
                quantity = line.product_uom_qty

                product_totals[product_id] = product_totals.get(product_id, 0) + quantity


        sorted_products = sorted(product_totals.items(), key=lambda x: x[1], reverse=True)
        print('sorted_products',sorted_products)

        top_five_products = sorted_products[:5]
        print('top_five_products',top_five_products)

        # Format data
        formatted_data = [{'product_id': product_id.id, 'product_name': product_id.name, 'total_sold': total} for
                          product_id, total in top_five_products]

        return formatted_data

    @api.model
    def calculate_last_week_sales_amount_days(self):
        # Calculate the start and end dates for the last week
        end_date = fields.Date.today()
        start_date = end_date - timedelta(days=7)

        #  sales amount by day of the week
        sales_by_day = {
            "Monday": 0,
            "Tuesday": 0,
            "Wednesday": 0,
            "Thursday": 0,
            "Friday": 0,
            "Saturday": 0,
            "Sunday": 0
        }


        last_week_sales_orders = self.env['sale.order'].search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
            ('state', '=', 'sale')  # confirmed (sale) orders
        ])

        # sales amount by day of the week
        for order in last_week_sales_orders:
            order_date = datetime.strptime(order.date_order, "%Y-%m-%d").date()
            day_of_week = order_date.strftime("%A")
            sales_by_day[day_of_week] += order.amount_total

        return sales_by_day


    @api.model
    def get_sales_data(self):

        sales_data = []
        sales_orders = self.env['sale.order'].search([])
        for order in sales_orders:
            sales_data.append({
                'date': order.date_order,
                'amount_total': order.amount_total,

            })

            print('kkkkkkk',sales_data)
        return sales_data

