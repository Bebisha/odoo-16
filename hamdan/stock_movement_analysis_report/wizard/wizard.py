# -*- coding: utf-8 -*-
import time

from odoo import models, fields, api


class StockMovementAnalysis(models.TransientModel):
    _name = 'stock.movement.analysis'
    _description = 'Stock  Report'

    type = fields.Selection([
        ('categories', 'Categories'),
        ('brand', 'Brand'), ('item', 'Item')], string='Report Based On', default='categories')
    product_id = fields.Many2one('product.product', 'Product')
    brand_id = fields.Many2one('product.brand', 'Brand')
    product_category_id = fields.Many2one('product.category', 'Product Category')
    date_to = fields.Date('Date To', default=lambda *a: time.strftime('%Y-%m-%d'))
    date_from = fields.Date('Date From', default=lambda *a: time.strftime('%Y-%m-%d'))
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )

    branch_id = fields.Many2one('res.branch', string='Branch', store=True,
                                help='Leave this field empty if this account is'
                                     ' shared between all branches')

    @api.onchange('company_id')
    def onchange_branch_id(self):
        self.branch_id = False
        self.product_id = False
        return {
            'domain': {
                'branch_id': [
                    ('company_id', '=', self.company_id.ids)
                ],
                'product_id': [
                    ('company_id', 'in', [False, self.company_id.id])
                ]

            }
        }

    @api.onchange('type')
    def _onchange_type(self):
        self.product_id = None
        self.brand_id = None
        self.product_category_id = None

    def print_report(self):
        data = {
            'form': self.read()[0],
        }
        ans = {}
        end = {}
        start_date = data['form']['date_from']
        stop_date = data['form']['date_to']
        quant_obj = self.env.get('stock.move')
        res = []
        result = []
        product_category_id = []
        product_brand_id = []
        if data['form'].get('product_category_id'):
            product_category_id = data['form']['product_category_id'][0]
        if data['form'].get('brand_id'):
            product_brand_id = data['form']['brand_id'][0]
        product_obj = self.env.get('product.product')
        if product_category_id:
            products = product_obj.search([('categ_id', '=', product_category_id)])
        elif product_brand_id:
            products = product_obj.search([('brand_id', '=', product_brand_id)])
        else:
            products = product_obj.search([])
        product_ids = products._ids
        if data['form'].get('product_id', False) and data['form']['product_id'][0] in product_ids:
            wizard_product_id = data['form']['product_id'][0]
            product_ids = [wizard_product_id]
        if self.type != 'item':
            for product in product_obj.browse(product_ids):
                product_dict = {}
                if self.branch_id:
                    domain = [('date', '<=', stop_date), ('date', '>=', start_date),
                              ('company_id', '=', self.company_id.id), ('branch_id', '=', self.branch_id.id),
                              ('product_id', '=', product.id)]
                else:
                    domain = [('date', '<=', stop_date), ('date', '>=', start_date),
                              ('company_id', '=', self.company_id.id), ('product_id', '=', product.id)]
                total_in_qty = 0.00
                total_in_cost = 0.00
                unit_in_price = 0.00
                total_out_qty = 0.00
                total_out_cost = 0.00
                unit_out_price = 0.00
                product_dict = {
                    'pname': product.name
                }
                for quant in quant_obj.sudo().search(domain):
                    if quant.picking_id.state == 'done':
                        if quant.picking_type_id.name == 'Receipts':
                            cost_total = 0.00
                            for n in quant.purchase_line_id.order_id.order_line:
                                cost_total += n.price_subtotal
                                unit_in_price = n.price_unit
                            total_in_qty += quant.product_uom_qty
                            total_in_cost += cost_total
                        if quant.picking_type_id.name == 'Delivery Orders':
                            cost_total = 0.00
                            for m in quant.sale_line_id.order_id.order_line:
                                if m.product_id.id == product.id:
                                    cost_total += m.price_subtotal
                                    unit_out_price = m.price_unit
                            total_out_qty += quant.product_uom_qty
                            total_out_cost += cost_total
                product_dict.update({'in_qty': total_in_qty,
                                     'in_cost': unit_in_price,
                                     'in_amount': total_in_cost,
                                     'out_qty': total_out_qty,
                                     'out_cost': unit_out_price,
                                     'out_amount': total_out_cost})
                res.append(product_dict)
            in_qty_total = 0.00
            in_amount_total = 0.00
            out_qty_total = 0.00
            out_amount_total = 0.00
            for i in res:
                in_qty_total += i['in_qty']
                in_amount_total += i['in_amount']
                out_qty_total += i['out_qty']
                out_amount_total += i['out_amount']
            ans.update({
                'in_qty_total': in_qty_total,
                'in_amount_total': in_amount_total,
                'out_qty_total': out_qty_total,
                'out_amount_total': out_amount_total})
            result.append(ans)
            data.update({'res': res})
            data.update({'result': result})
        if self.type == 'item':
            for product in product_obj.browse(product_ids):
                if self.branch_id:
                    domain = [('date', '<=', stop_date), ('date', '>=', start_date),
                              ('company_id', '=', self.company_id.id), ('branch_id', '=', self.branch_id.id),
                              ('product_id', '=', product.id),('stock_valuation_layer_ids', '!=', False)]
                else:
                    domain = [('date', '<=', stop_date), ('date', '>=', start_date),
                              ('stock_valuation_layer_ids', '!=', False),('company_id', '=', self.company_id.id), ('product_id', '=', product.id)]
                in_qty = 0.00
                in_cost = 0.00
                unit_in_price = 0.00
                out_qty = 0.00
                out_cost = 0.00
                in_quant = 0.00
                out_quant = 0.00
                unit_out_price = 0.00
                if self.branch_id:
                    beginning_stock = quant_obj.search(
                        [('date', '<=', start_date), ('company_id', '=', self.company_id.id),
                         ('branch_id', '=', self.branch_id.id),
                         ('stock_valuation_layer_ids', '!=', False),('product_id', '=', product.id), ('state', '=', 'done')])
                else:
                    beginning_stock = quant_obj.search(
                        [('date', '<=', start_date), ('company_id', '=', self.company_id.id),
                         ('product_id', '=', product.id), ('stock_valuation_layer_ids', '!=', False),
                         ('state', '=', 'done')])
                if beginning_stock:
                    open_qty = 0.00
                    for i in beginning_stock:
                        if i.picking_type_id.code == 'incoming':
                            if i.quantity_done:
                                in_quant = i.quantity_done
                                open_qty += in_quant
                            else:
                                in_quant = 0.00
                        elif i.picking_type_id.code == 'outgoing':
                            if i.quantity_done:
                                out_quant = i.quantity_done
                            else:
                                out_quant = 0.00
                            open_qty -= out_quant
                        else:
                            open_qty += i.quantity_done

                else:
                    open_qty = 0.00
                product_onhand = {'product_onhand': open_qty}
                data.update(product_onhand)
                entry = quant_obj.sudo().search(domain, order='date ASC')
                if entry:
                    for quant in entry:
                        product_dict = {}
                        if quant.picking_type_id.code == 'incoming':
                            cost_total = 0.00
                            # for n in quant.purchase_line_id.order_id.order_line:
                            #     cost_total += n.price_subtotal
                            #     unit_in_price = n.price_unit
                            doc_name = quant.picking_id.name
                            doc_type = quant.picking_type_id.name
                            in_qty = quant.quantity_done

                            date = quant.date.strftime("%d/%m/%Y %I:%M %p")
                            # date
                            # date = date.strftime("%I:%M" %p)
                            # in_cost = cost_total
                            product_dict.update({'type': quant.picking_type_id.code,
                                                 'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'in_qty': in_qty,
                                                 'out_qty': 0.0,
                                                 'int_qty': 0,
                                                 'product': product.name,
                                                 'date': date,
                                                 # 'in_amount': in_cost,
                                                 })
                            res.append(product_dict)
                        elif quant.picking_type_id.code == 'outgoing':
                            # for m in quant.picking_id.kg_actual_invoice_id.invoice_line_ids:
                            #     if m.product_id.id == product.id:
                            #         cost_total += m.price_subtotal
                            #         unit_out_price = m.price_unit
                            doc_name = quant.picking_id.name
                            doc_type = quant.picking_type_id.name
                            date = quant.date.strftime("%d/%m/%Y %I:%M %p")
                            out_qty = quant.quantity_done

                            product_dict.update({'type': quant.picking_type_id.code,
                                                 'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'in_qty': 0,
                                                 'out_qty': out_qty,
                                                 'int_qty': 0,
                                                 'product': product.name,
                                                 'date': date})
                            res.append(product_dict)
                        # else:
                            # for m in quant.picking_id.kg_actual_invoice_id.invoice_line_ids:
                            #     if m.product_id.id == product.id:
                            #         cost_total += m.price_subtotal
                            #         unit_out_price = m.price_unit
                            # doc_name = quant.picking_id.name
                            # doc_type = quant.picking_type_id.name
                            # date = quant.date.strftime("%d/%m/%Y %I:%M %p")
                            # in_qty = quant.quantity_done
                            #
                            # product_dict.update({'type': quant.picking_type_id.code,
                            #                      'doc_name': doc_name,
                            #                      'doc_type': doc_type,
                            #                      'in_qty': 0,
                            #                      'out_qty': 0.0,
                            #                      'int_qty': in_qty,
                            #                      'product': product.name,
                            #                      'date': date})
                            #
                            # res.append(product_dict)
                        data.update({'res': res})
                        data.update({'no_entries': False})
                    # else:
                    #     data.update({'no_entries': True})
                    #     product_dict = {'doc_name': 'No Entries',
                    #                     'doc_type': 'No Entries',
                    #                     'in_qty': 0,
                    #                     'out_qty': 0,
                    #                     'product': product.name,
                    #                     'date': False}
                    #     res.append(product_dict)
                    #     data.update({'res': res})
                else:
                    data.update({'no_entries': True})
                    product_dict = {'doc_name': 'No Entries',
                                    'doc_type': 'No Entries',
                                    'in_qty': 0,
                                    'out_qty': 0,
                                    'int_qty': 0,
                                    'product': product.name,
                                    'date': False}
                    res.append(product_dict)
                    data.update({'res': res})
        return self.env.ref('stock_movement_analysis_report.action_stock_movement_analysis_report').report_action(self,
                                                                                                                  data=data)
