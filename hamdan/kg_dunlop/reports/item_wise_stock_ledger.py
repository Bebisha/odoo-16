# -*- coding: utf-8 -*-
from odoo import models, fields, api,_
from odoo.exceptions import UserError, ValidationError


class ItemwiseStockLedger(models.AbstractModel):
    _name = 'report.kg_dunlop.item_wise_sl_template_id'

    def get_stock(self, record):
        product_pool = self.env['product.product'].search([('type', '=', 'product')]).mapped('id')
        if record.product_ids:
            product_filtered = self.env['product.product'].search(
                [('id', 'in', record.product_ids.ids), ('type', '=', 'product')]).mapped('id')
            return product_filtered
        return product_pool

    def get_location(self, record):
        locations = self.env['stock.location'].search([('is_hold_location', '!=', True)]).mapped('id')
        if record.is_incl_stock_hold_loc:
            locations = self.env['stock.location'].search([]).mapped('id')
        # locations = self.env['stock.location'].search([]).mapped('id')
        if record.location_ids:
            locations = self.env['stock.location'].search([('id', 'in', record.location_ids.ids)]).mapped('id')
        return locations

    def create_table_values(self, record, res, product_ids):
        query = '''
        select p.default_code as code,q.product_id,sum(q.quantity) as open_stock,sum(pu.product_qty) as 
        po_qty,sum(s.product_uom_qty) as sale_stock from stock_quant as q
        inner join product_product as p on p.id = q.product_id
        left join purchase_order_line as pu on pu.product_id = p.id
        left join sale_order_line as s on s.product_id = p.id
        where q.quantity > 0 and q.product_id in %s and q.location_id in %s and q.company_id=%s 
        group by p.default_code,q.product_id
        '''

        product_val = tuple(self.get_stock(record))
        location = tuple(self.get_location(record))

        cr = self._cr
        cr.execute(query, (product_val, location, record.company_id.id))
        stock_val = cr.dictfetchall()
        if stock_val:
            for rec in stock_val:
                product = self.env['product.product'].search([('id', '=', rec.get('product_id'))])
                po_qty= rec.get('po_qty') if rec.get('po_qty') else 0
                so_qty= rec.get('sale_stock') if rec.get('sale_stock') else 0
                rec.update({
                    'description': product.name,
                    'opn_stock_amt': rec.get('open_stock') * product.standard_price,
                    'po_stock_amt': po_qty * product.standard_price,
                    'sale_stock_amt': so_qty * product.standard_price,
                    'cl_stock': rec.get('open_stock') - (po_qty + so_qty),
                    'cl_stock_amt': (rec.get('open_stock') - (po_qty + so_qty)) * product.standard_price
                })
            return stock_val
        # else:
        #     return {
        #         'type': 'ir.actions.client',
        #         'tag': 'display_notification',
        #         'params': {
        #             'title': _("Nothing to clear"),
        #             'message': _("There are no quantities to clear."),
        #             'sticky': False,
        #         }
        #     }
            # raise UserError(_("There is no data to be printed"))

    def _get_report_values(self, docids, data=None):
        docs = self.env['stock.ledger.wizard'].browse(docids)
        return {
            'doc_ids': docs.ids,
            'doc_model': 'stock.ledger.wizard',
            'docs': docs,
            'get_products': self.get_stock,
            'create_table_values': self.create_table_values
        }
