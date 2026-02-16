from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class KgStockWizard(models.TransientModel):
    """Stock wizard."""

    _name = 'kg.stock.report.wizard'
    _description = 'Report Wizard'

    date_to = fields.Date(required=True, default=date.today(), string='As on')
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.company,
                                 string='Company')

    def button_kg_stock_report(self):

        query = """SELECT 
            t.id, UPPER(t.name->>'en_US') as product_name, t.default_code, u.name->>'en_US' as uom, SUM(quantity) as qty
            FROM  stock_valuation_layer
            INNER JOIN product_product p ON stock_valuation_layer.product_id = p.id
            INNER JOIN product_template t ON p.product_tmpl_id = t.id
            INNER JOIN uom_uom u ON t.uom_id = u.id
            WHERE stock_valuation_layer.create_date < '%s'
            AND stock_valuation_layer.company_id = '%s'
            AND t.type = 'product'

            GROUP BY t.id,u.id;""" % (self.date_to, self.company_id.id)

        self.env.cr.execute(query)
        query_result = self.env.cr.dictfetchall()

        if not query_result:
            raise ValidationError(_('No data in this date range'))

        data = {
            'company_id': self.company_id.name,
            'date_to': self.date_to,
            'values': query_result
        }

        return self.env.ref('kg_ultracare_inventory.action_kg_stock_report').with_context(
            landscape=False).report_action(self, data=data)











