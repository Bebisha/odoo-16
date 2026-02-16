# -*- coding: utf-8 -*-
import time
from datetime import timedelta, datetime

from odoo import models, fields


class StockLedger(models.TransientModel):
    _name = "stock.ledger.analysis"
    _description = 'Stock Ledger Report'

    date_to = fields.Date('Date To', default=lambda *a: time.strftime('%Y-%m-%d'))
    date_from = fields.Date('Date From', default=lambda *a: time.strftime('%Y-%m-%d'))
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        string="Company",
        required=True,
    )
    product_id = fields.Many2one('product.product', 'Product', domain=[('detailed_type', '=', 'product')])
    filter_value = fields.Boolean(
        string="Show With value", default=True
    )

    def print_ledger_report(self):
        data = {
            'form': self.read()[0],
        }
        start_date = data['form']['date_from']
        stop_date = data['form']['date_to']
        company_id = data['form']['company_id'][0]
        opening_date = start_date.strftime("%Y-%m-%d %H:%M:%S")
        res = []
        quant_obj = self.env.get('stock.move.line')
        product_obj = self.env.get('product.product')
        product_id = data['form']['product_id'][0]
        for product in product_obj.browse(product_id):
            domain = [('date', '<=', stop_date), ('date', '>=', start_date),
                      ('company_id', '=', self.company_id.id), ('product_id', '=', product.id),
                      ('state', '=', 'done')]

            total_stock_value = 0.00
            rate = 0.00
            pro = product.name
            if product.code:
                pro = product.name + "(" + product.code + ")"
            # date_previous = start_date + timedelta(days=-1)
            # date_previous = date_previous.strftime("%d-%b-%Y")
            # data.update({'date_prev': date_previous})
            company = self.env['res.company'].browse(company_id)
            currency = company.currency_id.name
            data.update({'product': pro})
            beginning_stock = quant_obj.search(
                [('date', '<', start_date), ('company_id', '=', self.company_id.id),
                 ('product_id', '=', product.id),
                 ('state', '=', 'done')])
            if beginning_stock:
                open_qty = 0.00
                for i in beginning_stock:
                    if i.move_id.picking_type_id.code == 'incoming':
                        if i.qty_done:
                            in_quant = i.qty_done
                            open_qty += in_quant
                        else:
                            in_quant = 0.00
                    elif i.move_id.picking_type_id.code == 'outgoing':
                        if i.qty_done:
                            out_quant = i.qty_done
                        else:
                            out_quant = 0.00
                        open_qty -= out_quant

                    # else:
                    #     open_qty += i.quantity_done

            else:
                open_qty = 0.00
            rate = 0
            product_onhand = {'product_onhand': open_qty
                              }
            data.update(product_onhand)
            stock_valuation = self.env['stock.valuation.layer'].search(
                [('create_date', '<=', opening_date), ('company_id', 'in', [False, self.company_id.id]),
                 ('product_id', '=', product.id)])
            if stock_valuation:
                total_stock_value = sum(stock_valuation.mapped('value'))
            else:
                rate = product.standard_price
            data.update({'opening_stock_value': total_stock_value,
                         'open_rate': rate})

            entry = quant_obj.search(domain, order='id ASC')
            unit_out_price = 0.00
            if self.filter_value:
                if entry:
                    for quant in entry:
                        uom = quant.product_uom_id.name
                        product_dict = {}

                        if quant.move_id.picking_type_id.code == 'incoming':
                            cost_total = 0.00
                            unit_in_price = 0.00
                            # pro_svl = self.env['stock.valuation.layer'].search(
                            #     [('company_id', '=', self.company_id.id),
                            #      ('product_id', '=', quant.product_id.id)]).filtered(
                            #     lambda x: x.create_date.date() <= quant.date.date())

                            doc_name = quant.picking_id.name
                            doc_type = quant.move_id.picking_type_id.name
                            in_qty = quant.qty_done
                            for n in quant.move_id.purchase_line_id.order_id.order_line:
                                unit_in_price = n.price_unit
                            # if pro_svl:
                            #     in_cost = sum(pro_svl.mapped('value'))
                            #     unit_in_price = in_cost/ quant.qty_done
                            #
                            # else:
                            # unit_in_price = quant.product_id.standard_price
                            in_cost = in_qty * unit_in_price

                            date = quant.date.strftime("%d-%b-%Y")
                            # in_cost = in_qty * unit_in_price
                            product_dict.update({'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'qty': in_qty,
                                                 'product': product.name,
                                                 'date': date,
                                                 'unit_price': unit_in_price,
                                                 'in_amount': in_cost,
                                                 })
                            res.append(product_dict)
                        elif quant.picking_type_id.code == 'outgoing':
                            pro_svl = self.env['stock.valuation.layer'].search(
                                [('company_id', '=', self.company_id.id),
                                 ('product_id', '=', quant.product_id.id)]).filtered(
                                lambda
                                    x: x.create_date.date() <= quant.date.date() and x.stock_move_id.picking_id.picking_type_id.code == 'outgoing')
                            out_cost = 0
                            doc_name = quant.picking_id.name
                            doc_type = quant.move_id.picking_type_id.name
                            date = quant.date.strftime("%d-%b-%Y")
                            out_qty = -quant.qty_done
                            if pro_svl:
                                for i in pro_svl:
                                    unit_out_price = i.unit_cost
                                    if not unit_out_price:
                                        out_cost = i.value
                                        unit_out_price = out_cost / quant.qty_done
                            else:
                                unit_out_price = quant.product_id.standard_price
                                out_cost = out_qty * unit_out_price
                            product_dict.update({'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'qty': out_qty,
                                                 'product': product.name,
                                                 'date': date,
                                                 'unit_price': unit_out_price,
                                                 'in_amount': out_cost,
                                                 })
                            res.append(product_dict)
                        # else:
                        #     doc_name = quant.picking_id.name
                        #     doc_type = quant.picking_type_id.name
                        #     date = quant.date.strftime("%d-%b-%Y")
                        #     int_qty = quant.quantity_done
                        #     out_cost = int_qty * unit_out_price
                        #     product_dict.update({'doc_name': doc_name,
                        #                          'doc_type': doc_type,
                        #                          'qty': int_qty,
                        #                          'product': product.name,
                        #                          'date': date,
                        #                          'unit_price': unit_out_price,
                        #                          'in_amount': out_cost,
                        #                          })
                        #     res.append(product_dict)
                        data.update({'res': res,
                                     'uom': uom,
                                     'currency': currency})
                        data.update({'no_entries': False})

                else:
                    data.update({'no_entries': True})
                    data.update({
                        'uom': 'No',
                        'currency': currency})

            else:
                if entry:
                    for quant in entry:
                        uom = quant.product_uom_id.name

                        product_dict = {}

                        if quant.move_id.picking_type_id.code == 'incoming':
                            cost_total = 0.00
                            # for n in quant.purchase_line_id.order_id.order_line:
                            #     cost_total += n.price_subtotal
                            #     unit_in_price = n.price_unit
                            doc_name = quant.picking_id.name
                            doc_type = quant.move_id.picking_type_id.name
                            in_qty = quant.qty_done

                            date = quant.date.strftime("%d-%b-%Y")
                            # date
                            # date = date.strftime("%I:%M" %p)
                            # in_cost = cost_total
                            product_dict.update({'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'in_qty': in_qty,
                                                 'out_qty': 0.0,
                                                 'int_qty': 0,
                                                 'product': product.name,
                                                 'date': date,
                                                 })
                            res.append(product_dict)
                        elif quant.move_id.picking_type_id.code == 'outgoing':
                            # for m in quant.picking_id.kg_actual_invoice_id.invoice_line_ids:
                            #     if m.product_id.id == product.id:
                            #         cost_total += m.price_subtotal
                            #         unit_out_price = m.price_unit
                            doc_name = quant.picking_id.name
                            doc_type = quant.move_id.picking_type_id.name
                            date = quant.date.strftime("%d-%b-%Y")
                            out_qty = quant.qty_done
                            product_dict.update({'doc_name': doc_name,
                                                 'doc_type': doc_type,
                                                 'in_qty': 0,
                                                 'out_qty': out_qty,
                                                 'product': product.name,
                                                 'date': date})
                            res.append(product_dict)
                        # else:
                        #     doc_name = quant.picking_id.name
                        #     doc_type = quant.picking_type_id.name
                        #     date = quant.date.strftime("%d-%b-%Y")
                        #     int_qty = quant.quantity_done
                        #     out_cost = int_qty * unit_out_price
                        #     product_dict.update({'doc_name': doc_name,
                        #                          'doc_type': doc_type,
                        #                          'out_qty': 0,
                        #                          'in_qty': int_qty,
                        #                          'product': product.name,
                        #                          'date': date,
                        #                          'unit_price': unit_out_price,
                        #                          'in_amount': out_cost,
                        #                          })
                        #     res.append(product_dict)
                        data.update({'res': res,
                                     'uom': uom})
                        data.update({'no_entries': False})

                else:
                    data.update({'no_entries': True})
                    data.update({'uom': 'No'})
                    product_dict = {'doc_name': 'No Entries',
                                    'doc_type': 'No Entries',
                                    'in_qty': 0,
                                    'out_qty': 0,
                                    'product': product.name,
                                    'date': False}
                    res.append(product_dict)
                    data.update({'res': res})
        return self.env.ref('stock_movement_analysis_report.action_stock_ledger_report').report_action(self,
                                                                                                       data=data)
