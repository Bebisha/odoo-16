
from odoo import models, fields, api
from datetime import datetime,date

from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'


    @api.model
    def create(self, vals):
        if isinstance(vals, list):
            vals = vals[0] if vals else {}

        if vals.get('name', '/') == '/':
            today = datetime.today()
            today_date = date.today()
            today_year = today_date.year
            today_month = str(today_date.strftime("%b")).upper()
            fiscal_year = self.env['account.fiscal.year'].search([
                ('date_from', '<=', today_date),
                ('date_to', '>=', today_date),
                ('company_id', '=', self.env.company.id)], limit=1)
            if fiscal_year:
                fiscal_year_name = f"{fiscal_year.date_from.year}-{fiscal_year.date_to.year}"

                so_seq = 'SO' + '/' + today_month + '/' + str(fiscal_year_name) + '/' + self.env[
                    'ir.sequence'].next_by_code('kg.sale.order.seq')
                vals['name'] = so_seq or '/'
            else:
                raise UserError("Please configure fiscal years")

        return super(SaleOrder, self).create(vals)