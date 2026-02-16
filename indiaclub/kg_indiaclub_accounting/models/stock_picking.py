
from odoo import models, fields, api,_
from datetime import datetime,date

from odoo.exceptions import ValidationError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    @api.model_create_multi
    def create(self, vals_list):
        scheduled_dates = []
        for vals in vals_list:
            defaults = self.default_get(['name', 'picking_type_id'])
            picking_type = self.env['stock.picking.type'].browse(
                vals.get('picking_type_id', defaults.get('picking_type_id')))
            if vals.get('name', '/') == '/' and defaults.get('name', '/') == '/' and vals.get('picking_type_id',
                                                                                              defaults.get(
                                                                                                      'picking_type_id')):
                do_prefix=picking_type.sequence_id.prefix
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

                    do_seq = do_prefix + today_month + '/' + str(fiscal_year_name) + '/' + self.env[
                        'ir.sequence'].next_by_code('kg.stock.picking.seq')
                    if picking_type.sequence_id:
                        vals['name'] = do_seq

                else:
                    raise ValidationError("Please Configure Fiscal Years")


        return super(StockPicking, self).create(vals_list)