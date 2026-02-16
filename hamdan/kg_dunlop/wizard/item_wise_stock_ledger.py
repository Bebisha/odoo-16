# -*- coding: utf-8 -*-
from odoo import models, fields, api


class StockLedgerWizard(models.TransientModel):
    _name = 'stock.ledger.wizard'
    _description = 'Stock Ledger wizard'

    date_from = fields.Date('Date From')
    date_to = fields.Date('Date To', default=fields.Date.today())
    company_id = fields.Many2one('res.company', string='Company', required="1", default=lambda self: self.env.company)
    is_incl_stock_hold_loc = fields.Boolean('Include Stock Hold Location')
    location_ids = fields.Many2many('stock.location', string='Locations')
    product_ids = fields.Many2many('product.product', string='Product', domain=[('type', '=', 'product')])

    @api.onchange('is_incl_stock_hold_loc')
    def _onchange_stock_location(self):
        location = self.env['stock.location'].search([('is_hold_location', '!=', True)])
        if self.is_incl_stock_hold_loc:
            location = self.env['stock.location'].search([])
        return {
            'domain': {
                'location_ids': [
                    ('id', 'in', location.ids)
                ]
            }
        }

    def print_pdf(self):
        data = {}
        data['form'] = self.read()[0]
        return self.env.ref('kg_dunlop.item_wise_stock_ledger_pdf_report').report_action(self, data=None)
