from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from base64 import encodebytes
from io import BytesIO
from datetime import datetime

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class PurchaseAnalysisWizard(models.TransientModel):
    """Purchase Analysis wizard."""

    _name = 'purchase.analysis.report.wizard'
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    supplier_wise = fields.Boolean(string="Supplier Wise", default=False)
    group_wise = fields.Boolean(string="Group Wise", default=False)
    category_wise = fields.Boolean(string="Category Wise", default=False)

    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)

    def button_purchase_analysis_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

        vals = []
        po_line_id = self.env['purchase.order.line'].search(
            [('order_id.effective_date', '>=', self.date_from), ('order_id.effective_date', '<=', self.date_to),
             ('order_id.state', 'in', ['purchase', 'done'])], order='product_id asc')

        if not self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            product_mapped = po_line_id.mapped('product_id')
            for pro in product_mapped:
                product_po_line = po_line_id.filtered(lambda line: line.product_id.id == pro.id)

                stock_move_ids = self.env['stock.move'].search(
                    [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                stock_return_id = stock_move_ids.filtered(
                    lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                purchase_return = sum(stock_return_id.mapped('quantity_done'))

                purchase_amount = sum(product_po_line.mapped('price_total'))
                quantity = sum(product_po_line.mapped('product_qty'))

                list_vals = {
                    'product_code': pro.default_code.upper(),
                    'product_name': pro.name.upper(),
                    'purchase_amount': purchase_amount,
                    'purchase_return': purchase_return,
                    'quantity': quantity,
                    'purchase_date': product_po_line[0].date_approve,
                }

                vals.append(list_vals)

        if not self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                aml_sup_vals = {
                    'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                    'supplier_name': sup.name.upper() if sup.name else '',
                    'list_vals': []
                }
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                product_mapped = list(set(filtered_supplier.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_supplier.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_sup_vals['list_vals'].append(aml_data)
                vals.append(aml_sup_vals)

        if self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                aml_gp_vals = {
                    'group_code': gp.code.upper() if gp.code else '',
                    'group_name': gp.name.upper() if gp.name else '',
                    'list_vals': []
                }
                filtered_product_group = po_line_id.filtered(
                    lambda line: line.product_id.product_group.id == gp.id)
                product_mapped = list(set(filtered_product_group.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_group.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))
                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_gp_vals['list_vals'].append(aml_data)
                vals.append(aml_gp_vals)

        if not self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            category_mapped = list(set(po_line_id.mapped('product_id.categ_id')))
            for categ in category_mapped:
                aml_cate_vals = {
                    'category_name': categ.name.upper() if categ.name else '',
                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                    'list_vals': []
                }
                filtered_product_categ = po_line_id.filtered(
                    lambda line: line.product_id.categ_id.id == categ.id)
                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_categ.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_cate_vals['list_vals'].append(aml_data)
                vals.append(aml_cate_vals)

        if self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))
                if group_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'list_vals': []
                        }
                        filtered_product_group = filtered_supplier.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_group.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_group.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_gp_vals['list_vals'].append(aml_data)
                        aml_sup_vals['group_vals'].append(aml_gp_vals)
                    vals.append(aml_sup_vals)

        if not self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                category_mapped = list(set(filtered_supplier.mapped('product_id.categ_id')))
                if category_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'categ_vals': []
                    }
                    for categ in category_mapped:
                        aml_cate_vals = {
                            'category_name': categ.name.upper() if categ.name else '',
                            'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                            'list_vals': []
                        }
                        filtered_product_categ = filtered_supplier.filtered(
                            lambda line: line.product_id.categ_id.id == categ.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_sup_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_sup_vals)

        if self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                filtered_group = po_line_id.filtered(lambda line: line.product_id.product_group.id == gp.id)
                category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                if category_mapped:
                    aml_gp_vals = {
                        'group_code': gp.code.upper() if gp.code else '',
                        'group_name': gp.name.upper() if gp.name else '',
                        'categ_vals': []
                    }
                    for categ in category_mapped:
                        aml_cate_vals = {
                            'category_name': categ.name.upper() if categ.name else '',
                            'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                            'list_vals': []
                        }
                        filtered_product_categ = po_line_id.filtered(
                            lambda
                                line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_gp_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_gp_vals)

        if self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))
                if group_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'categ_vals': []
                        }
                        filtered_group = po_line_id.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                        if category_mapped:
                            for categ in category_mapped:
                                aml_cate_vals = {
                                    'category_name': categ.name.upper() if categ.name else '',
                                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                                    'list_vals': []
                                }
                                filtered_product_categ = po_line_id.filtered(
                                    lambda
                                        line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                                for pro in product_mapped:
                                    product_po_line = filtered_product_categ.filtered(
                                        lambda line: line.product_id.id == pro.id)

                                    stock_move_ids = self.env['stock.move'].search(
                                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                                    stock_return_id = stock_move_ids.filtered(
                                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                                    purchase_amount = sum(product_po_line.mapped('price_total'))
                                    quantity = sum(product_po_line.mapped('product_qty'))

                                    aml_data = {
                                        'product_code': pro.default_code.upper() if pro.default_code else '',
                                        'product_name': pro.name.upper() if pro.name else '',
                                        'purchase_amount': purchase_amount,
                                        'purchase_return': purchase_return,
                                        'quantity': quantity,
                                        'purchase_date': product_po_line[0].date_approve,
                                    }
                                    aml_cate_vals['list_vals'].append(aml_data)
                                aml_gp_vals['categ_vals'].append(aml_cate_vals)
                            aml_sup_vals['group_vals'].append(aml_gp_vals)
                        vals.append(aml_sup_vals)

        if not vals:
            raise ValidationError(_('No data in this date range'))

        data = {
            'from_date': self.date_from,
            'to_date': self.date_to,
            'currency_id': self.currency_id,
            'company_name': self.company_id.name,
            'company_zip': self.company_id.zip,
            'company_state': self.company_id.state_id.name,
            'company_country': self.company_id.country_id.name,
            'supplier_wise': self.supplier_wise,
            'group_wise': self.group_wise,
            'category_wise': self.category_wise,
            'values': vals
        }

        return self.env.ref('kg_ultracare_purchase.action_purchase_analysis_report').with_context(
            landscape=False).report_action(self, data=data)

    def view_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

        vals = []
        po_line_id = self.env['purchase.order.line'].search(
            [('order_id.effective_date', '>=', self.date_from), ('order_id.effective_date', '<=', self.date_to),
             ('order_id.state', 'in', ['purchase', 'done'])], order='product_id asc')

        if not self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            product_mapped = po_line_id.mapped('product_id')
            for pro in product_mapped:
                product_po_line = po_line_id.filtered(lambda line: line.product_id.id == pro.id)

                stock_move_ids = self.env['stock.move'].search(
                    [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                stock_return_id = stock_move_ids.filtered(
                    lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                purchase_return = sum(stock_return_id.mapped('quantity_done'))

                purchase_amount = sum(product_po_line.mapped('price_total'))
                quantity = sum(product_po_line.mapped('product_qty'))

                list_vals = {
                    'product_code': pro.default_code.upper(),
                    'product_name': pro.name.upper(),
                    'purchase_amount': purchase_amount,
                    'purchase_return': purchase_return,
                    'quantity': quantity,
                    'purchase_date': product_po_line[0].date_approve,
                }

                vals.append(list_vals)

        if not self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                aml_sup_vals = {
                    'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                    'supplier_name': sup.name.upper() if sup.name else '',
                    'list_vals': []
                }
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                product_mapped = list(set(filtered_supplier.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_supplier.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_sup_vals['list_vals'].append(aml_data)
                vals.append(aml_sup_vals)

        if self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                aml_gp_vals = {
                    'group_code': gp.code.upper() if gp.code else '',
                    'group_name': gp.name.upper() if gp.name else '',
                    'list_vals': []
                }
                filtered_product_group = po_line_id.filtered(
                    lambda line: line.product_id.product_group.id == gp.id)
                product_mapped = list(set(filtered_product_group.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_group.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))
                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_gp_vals['list_vals'].append(aml_data)
                vals.append(aml_gp_vals)

        if not self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            category_mapped = list(set(po_line_id.mapped('product_id.categ_id')))
            for categ in category_mapped:
                aml_cate_vals = {
                    'category_name': categ.name.upper() if categ.name else '',
                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                    'list_vals': []
                }
                filtered_product_categ = po_line_id.filtered(
                    lambda line: line.product_id.categ_id.id == categ.id)
                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_categ.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    quantity = sum(product_po_line.mapped('product_qty'))

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper() if pro.name else '',
                        'purchase_amount': purchase_amount,
                        'purchase_return': purchase_return,
                        'quantity': quantity,
                        'purchase_date': product_po_line[0].date_approve,
                    }
                    aml_cate_vals['list_vals'].append(aml_data)
                vals.append(aml_cate_vals)

        if self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))
                if group_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'list_vals': []
                        }
                        filtered_product_group = filtered_supplier.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_group.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_group.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_gp_vals['list_vals'].append(aml_data)
                        aml_sup_vals['group_vals'].append(aml_gp_vals)
                    vals.append(aml_sup_vals)

        if not self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                category_mapped = list(set(filtered_supplier.mapped('product_id.categ_id')))
                if category_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'categ_vals': []
                    }
                    for categ in category_mapped:
                        aml_cate_vals = {
                            'category_name': categ.name.upper() if categ.name else '',
                            'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                            'list_vals': []
                        }
                        filtered_product_categ = filtered_supplier.filtered(
                            lambda line: line.product_id.categ_id.id == categ.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_sup_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_sup_vals)

        if self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                filtered_group = po_line_id.filtered(lambda line: line.product_id.product_group.id == gp.id)
                category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                if category_mapped:
                    aml_gp_vals = {
                        'group_code': gp.code.upper() if gp.code else '',
                        'group_name': gp.name.upper() if gp.name else '',
                        'categ_vals': []
                    }
                    for categ in category_mapped:
                        aml_cate_vals = {
                            'category_name': categ.name.upper() if categ.name else '',
                            'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                            'list_vals': []
                        }
                        filtered_product_categ = po_line_id.filtered(
                            lambda
                                line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))

                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            quantity = sum(product_po_line.mapped('product_qty'))

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'purchase_amount': purchase_amount,
                                'purchase_return': purchase_return,
                                'quantity': quantity,
                                'purchase_date': product_po_line[0].date_approve,
                            }
                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_gp_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_gp_vals)

        if self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))
                if group_mapped:
                    aml_sup_vals = {
                        'supplier_code': sup.vendor_code.upper() if sup.vendor_code else '',
                        'supplier_name': sup.name.upper() if sup.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'categ_vals': []
                        }
                        filtered_group = po_line_id.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                        if category_mapped:
                            for categ in category_mapped:
                                aml_cate_vals = {
                                    'category_name': categ.name.upper() if categ.name else '',
                                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                                    'list_vals': []
                                }
                                filtered_product_categ = po_line_id.filtered(
                                    lambda
                                        line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                                for pro in product_mapped:
                                    product_po_line = filtered_product_categ.filtered(
                                        lambda line: line.product_id.id == pro.id)

                                    stock_move_ids = self.env['stock.move'].search(
                                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                                    stock_return_id = stock_move_ids.filtered(
                                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')
                                    purchase_return = sum(stock_return_id.mapped('quantity_done'))

                                    purchase_amount = sum(product_po_line.mapped('price_total'))
                                    quantity = sum(product_po_line.mapped('product_qty'))

                                    aml_data = {
                                        'product_code': pro.default_code.upper() if pro.default_code else '',
                                        'product_name': pro.name.upper() if pro.name else '',
                                        'purchase_amount': purchase_amount,
                                        'purchase_return': purchase_return,
                                        'quantity': quantity,
                                        'purchase_date': product_po_line[0].date_approve,
                                    }
                                    aml_cate_vals['list_vals'].append(aml_data)
                                aml_gp_vals['categ_vals'].append(aml_cate_vals)
                            aml_sup_vals['group_vals'].append(aml_gp_vals)
                        vals.append(aml_sup_vals)
        if not vals:
            raise ValidationError(_('No data in this date range'))

        data = {
            'from_date': self.date_from,
            'to_date': self.date_to,
            'currency_id': self.currency_id,
            'company_name': self.company_id.name,
            'company_zip': self.company_id.zip,
            'company_state': self.company_id.state_id.name,
            'company_country': self.company_id.country_id.name,
            'supplier_wise': self.supplier_wise,
            'group_wise': self.group_wise,
            'category_wise': self.category_wise,
            'values': vals
        }

        return self.env.ref('kg_ultracare_purchase.action_purchase_analysis_report_html').with_context(
            landscape=False).report_action(self, data=data)

    def print_purchase_analysis_excel(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))

        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_modeaccount.movel': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())

        report_name = 'Purchase Analysis Excel'
        self.write({'fileout': fout, 'fileout_filename': report_name})
        file_io.close()

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + report_name,
        }

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Purchase Analysis Excel')
        heading = workbook.add_format({'border': 2, 'bold': True, 'font_size': 10})
        align = workbook.add_format({'border': 1, 'font_size': 10})

        style_specifications_white_left = workbook.add_format()
        style_specifications_white_left.set_fg_color('white')
        style_specifications_white_left.set_font_name('Times New Roman')
        style_specifications_white_left.set_bold()
        style_specifications_white_left.set_text_wrap()
        style_specifications_white_left.set_align('left')

        style_specifications_white_center = workbook.add_format()
        style_specifications_white_center.set_fg_color('white')
        style_specifications_white_center.set_font_name('Times New Roman')
        style_specifications_white_center.set_bold()
        style_specifications_white_center.set_text_wrap()
        style_specifications_white_center.set_align('center')
        style_specifications_white_center.set_font_color('#8A2BE2')

        style_specifications_red_left = workbook.add_format()
        style_specifications_red_left.set_fg_color('white')
        style_specifications_red_left.set_font_name('Times New Roman')
        style_specifications_red_left.set_bold()
        style_specifications_red_left.set_text_wrap()
        style_specifications_red_left.set_align('left')
        style_specifications_red_left.set_font_color('#fc0307')

        style_specification_data_blue = workbook.add_format()
        style_specification_data_blue.set_fg_color('#9ACEEB')
        style_specification_data_blue.set_font_name('Times New Roman')
        style_specification_data_blue.set_bold()
        style_specification_data_blue.set_text_wrap()
        style_specification_data_blue.set_align('left')
        style_specification_data_blue.set_border()

        style_specification_data_white = workbook.add_format()
        style_specification_data_white.set_fg_color('white')
        style_specification_data_white.set_font_name('Times New Roman')
        style_specification_data_white.set_bold()
        style_specification_data_white.set_text_wrap()
        style_specification_data_white.set_align('left')
        style_specification_data_white.set_border()

        style_specification_data_white_right = workbook.add_format()
        style_specification_data_white_right.set_fg_color('white')
        style_specification_data_white_right.set_font_name('Times New Roman')
        style_specification_data_white_right.set_bold()
        style_specification_data_white_right.set_text_wrap()
        style_specification_data_white_right.set_align('right')
        style_specification_data_white_right.set_border()

        style_specification_data_brown = workbook.add_format()
        style_specification_data_brown.set_fg_color('#96e281')
        style_specification_data_brown.set_font_name('Times New Roman')
        style_specification_data_brown.set_bold()
        style_specification_data_brown.set_text_wrap()
        style_specification_data_brown.set_align('left')
        style_specification_data_brown.set_border()
        style_specification_data_brown.set_font_color('#800000')

        style_specification_data_green = workbook.add_format()
        style_specification_data_green.set_fg_color('#d4d4aa')
        style_specification_data_green.set_font_name('Times New Roman')
        style_specification_data_green.set_bold()
        style_specification_data_green.set_text_wrap()
        style_specification_data_green.set_align('left')
        style_specification_data_green.set_border()
        style_specification_data_green.set_font_color('#8A2BE2')

        style_specification_data_grey = workbook.add_format()
        style_specification_data_grey.set_fg_color('#c2d6d6')
        style_specification_data_grey.set_font_name('Times New Roman')
        style_specification_data_grey.set_bold()
        style_specification_data_grey.set_text_wrap()
        style_specification_data_grey.set_align('left')
        style_specification_data_grey.set_border()
        style_specification_data_grey.set_font_color('#800000')

        style_specification_data_indigo = workbook.add_format()
        style_specification_data_indigo.set_fg_color('#c2d6d6')
        style_specification_data_indigo.set_font_name('Times New Roman')
        style_specification_data_indigo.set_bold()
        style_specification_data_indigo.set_text_wrap()
        style_specification_data_indigo.set_align('left')
        style_specification_data_indigo.set_border()
        style_specification_data_indigo.set_font_color('#ff3300')

        style_specifications_yellow = workbook.add_format()
        style_specifications_yellow.set_fg_color('#ffff94')
        style_specifications_yellow.set_font_name('Times New Roman')
        style_specifications_yellow.set_bold()
        style_specifications_yellow.set_text_wrap()
        style_specifications_yellow.set_align('right')
        style_specifications_yellow.set_border()

        sheet.set_column(0, 0, 20)
        sheet.set_column(1, 1, 50)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, 3, 15)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 15)

        row = 0
        col = 0
        sheet.merge_range(row, col, row, col + 1, str(self.company_id.name),
                          style_specifications_white_left)

        row = row + 1
        sheet.merge_range(row, col, row, col + 4, "PO BOX : " + str(self.company_id.zip) + ", " + str(
            self.company_id.state_id.name) + ", " + str(self.company_id.country_id.name)
                          , style_specifications_white_left)

        row = row + 2
        sheet.merge_range(row, col, row, col + 5, 'PURCHASE ANALYSIS',
                          style_specifications_white_center)

        row = row + 2
        sheet.merge_range(row, col, row, col + 10,
                          "Sort by Supplier,Group,Category Date Between : " + str(self.date_from) + " and " + str(
                              self.date_to),
                          style_specifications_red_left)

        row = row + 1

        po_line_id = self.env['purchase.order.line'].search(
            [('order_id.effective_date', '>=', self.date_from), ('order_id.effective_date', '<=', self.date_to),
             ('order_id.state', 'in', ['purchase', 'done'])], order='product_id asc, id desc')

        if not self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            product_mapped = po_line_id.mapped('product_id')

            header_row = row + 2
            header_col = col
            sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
            sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
            sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
            sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
            sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
            sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

            row = row + 2
            for pro in product_mapped:
                product_po_line = po_line_id.filtered(lambda line: line.product_id.id == pro.id)
                stock_move_ids = self.env['stock.move'].search(
                    [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                stock_return_id = stock_move_ids.filtered(
                    lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                product_code = pro.default_code.upper()
                product_name = pro.name.upper()
                purchase_amount = sum(product_po_line.mapped('price_total'))
                purchase_return = sum(stock_return_id.mapped('quantity_done'))
                quantity = sum(product_po_line.mapped('product_qty'))
                purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                row = row + 1
                col = col
                sheet.write(row, col, product_code, style_specification_data_white)
                sheet.write(row, col + 1, product_name, style_specification_data_white)
                sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

        if not self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                supplier_code = sup.vendor_code.upper() if sup.vendor_code else ''
                supplier_name = sup.name.upper() if sup.name else ''

                row = row + 1
                col = col
                sheet.write(row, col, supplier_code, style_specification_data_brown)
                sheet.merge_range(row, col + 1, row, col + 5, supplier_name, style_specification_data_brown)

                header_row = row + 1
                header_col = col
                sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                row = row + 1

                sum_purchase_amount = 0
                sum_purchase_return = 0
                sum_qty = 0

                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                product_mapped = list(set(filtered_supplier.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_supplier.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                    product_code = pro.default_code.upper()
                    product_name = pro.name.upper()
                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))
                    quantity = sum(product_po_line.mapped('product_qty'))
                    purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                    sum_qty += quantity
                    sum_purchase_amount += purchase_amount
                    sum_purchase_return += purchase_return

                    row = row + 1
                    col = col
                    sheet.write(row, col, product_code, style_specification_data_white)
                    sheet.write(row, col + 1, product_name, style_specification_data_white)
                    sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                row = row + 1
                col = col
                sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                row = row + 1
                col = col

        if self.group_wise and not self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                group_code = gp.code.upper() if gp.code else ''
                group_name = gp.name.upper() if gp.name else ''

                row = row + 1
                col = col
                sheet.write(row, col, group_code, style_specification_data_brown)
                sheet.merge_range(row, col + 1, row, col + 5, group_name, style_specification_data_brown)

                header_row = row + 1
                header_col = col
                sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                row = row + 1

                sum_purchase_amount = 0
                sum_purchase_return = 0
                sum_qty = 0

                filtered_product_group = po_line_id.filtered(
                    lambda line: line.product_id.product_group.id == gp.id)
                product_mapped = list(set(filtered_product_group.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_group.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                    product_code = pro.default_code.upper()
                    product_name = pro.name.upper()
                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))
                    quantity = sum(product_po_line.mapped('product_qty'))
                    purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                    sum_qty += quantity
                    sum_purchase_amount += purchase_amount
                    sum_purchase_return += purchase_return

                    row = row + 1
                    col = col
                    sheet.write(row, col, product_code, style_specification_data_white)
                    sheet.write(row, col + 1, product_name, style_specification_data_white)
                    sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                row = row + 1
                col = col
                sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                row = row + 1
                col = col

        if not self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            category_mapped = list(set(po_line_id.mapped('product_id.categ_id')))
            for categ in category_mapped:
                category_name = categ.name.upper() if categ.name else ''
                category_parent_name = categ.parent_id.name.upper() if categ.parent_id.name else ''

                row = row + 1
                col = col
                sheet.write(row, col, category_name, style_specification_data_grey)
                sheet.merge_range(row, col + 1, row, col + 5, category_parent_name, style_specification_data_grey)

                header_row = row + 1
                header_col = col
                sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                row = row + 1

                sum_purchase_amount = 0
                sum_purchase_return = 0
                sum_qty = 0

                filtered_product_categ = po_line_id.filtered(
                    lambda line: line.product_id.categ_id.id == categ.id)
                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                for pro in product_mapped:
                    product_po_line = filtered_product_categ.filtered(
                        lambda line: line.product_id.id == pro.id)

                    stock_move_ids = self.env['stock.move'].search(
                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                    stock_return_id = stock_move_ids.filtered(
                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                    product_code = pro.default_code.upper()
                    product_name = pro.name.upper()
                    purchase_amount = sum(product_po_line.mapped('price_total'))
                    purchase_return = sum(stock_return_id.mapped('quantity_done'))
                    quantity = sum(product_po_line.mapped('product_qty'))
                    purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                    sum_qty += quantity
                    sum_purchase_amount += purchase_amount
                    sum_purchase_return += purchase_return

                    row = row + 1
                    col = col
                    sheet.write(row, col, product_code, style_specification_data_white)
                    sheet.write(row, col + 1, product_name, style_specification_data_white)
                    sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                    sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                row = row + 1
                col = col
                sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                row = row + 1
                col = col

        if self.group_wise and not self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))
                if group_mapped:
                    supplier_code = sup.vendor_code.upper() if sup.vendor_code else ''
                    supplier_name = sup.name.upper() if sup.name else ''

                    row = row + 1
                    col = col
                    sheet.write(row, col, supplier_code, style_specification_data_brown)
                    sheet.merge_range(row, col + 1, row, col + 5, supplier_name, style_specification_data_brown)

                    for gp in group_mapped:
                        group_code = gp.code.upper() if gp.code else ''
                        group_name = gp.name.upper() if gp.name else ''

                        row = row + 1
                        col = col
                        sheet.write(row, col, group_code, style_specification_data_indigo)
                        sheet.merge_range(row, col + 1, row, col + 5, group_name, style_specification_data_indigo)

                        header_row = row + 1
                        header_col = col
                        sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                        sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                        sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                        sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                        row = row + 1

                        sum_purchase_amount = 0
                        sum_purchase_return = 0
                        sum_qty = 0

                        filtered_product_group = filtered_supplier.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_group.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_group.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                            product_code = pro.default_code.upper()
                            product_name = pro.name.upper()
                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))
                            quantity = sum(product_po_line.mapped('product_qty'))
                            purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                            sum_qty += quantity
                            sum_purchase_amount += purchase_amount
                            sum_purchase_return += sum_purchase_return

                            row = row + 1
                            col = col
                            sheet.write(row, col, product_code, style_specification_data_white)
                            sheet.write(row, col + 1, product_name, style_specification_data_white)
                            sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                        row = row + 1
                        col = col
                        sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                        row = row + 1
                        col = col

        if not self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                category_mapped = list(set(filtered_supplier.mapped('product_id.categ_id')))

                if category_mapped:
                    supplier_code = sup.vendor_code.upper() if sup.vendor_code else ''
                    supplier_name = sup.name.upper() if sup.name else ''

                    row = row + 1
                    col = col
                    sheet.write(row, col, supplier_code, style_specification_data_brown)
                    sheet.merge_range(row, col + 1, row, col + 5, supplier_name, style_specification_data_brown)

                    for categ in category_mapped:
                        category_name = categ.name.upper() if categ.name else ''
                        category_parent_name = categ.parent_id.name.upper() if categ.parent_id.name else ''

                        row = row + 1
                        col = col
                        sheet.write(row, col, category_name, style_specification_data_indigo)
                        sheet.merge_range(row, col + 1, row, col + 5, category_parent_name,
                                          style_specification_data_indigo)

                        header_row = row + 1
                        header_col = col
                        sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                        sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                        sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                        sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                        row = row + 1

                        sum_purchase_amount = 0
                        sum_purchase_return = 0
                        sum_qty = 0

                        filtered_product_categ = filtered_supplier.filtered(
                            lambda line: line.product_id.categ_id.id == categ.id and line.partner_id.id == sup.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                            product_code = pro.default_code.upper()
                            product_name = pro.name.upper()
                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))
                            quantity = sum(product_po_line.mapped('product_qty'))
                            purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                            sum_qty += quantity
                            sum_purchase_amount += purchase_amount
                            sum_purchase_return += purchase_return

                            row = row + 1
                            col = col
                            sheet.write(row, col, product_code, style_specification_data_white)
                            sheet.write(row, col + 1, product_name, style_specification_data_white)
                            sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                        row = row + 1
                        col = col
                        sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                        row = row + 1
                        col = col

        if self.group_wise and self.category_wise and not self.supplier_wise and po_line_id:
            group_mapped = list(set(po_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                filtered_group = po_line_id.filtered(lambda line: line.product_id.product_group.id == gp.id)
                category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                if category_mapped:
                    group_code = gp.code.upper() if gp.code else ''
                    group_name = gp.name.upper() if gp.name else ''

                    row = row + 1
                    col = col
                    sheet.write(row, col, group_code, style_specification_data_brown)
                    sheet.merge_range(row, col + 1, row, col + 5, group_name, style_specification_data_brown)

                    for categ in category_mapped:
                        category_name = categ.name.upper() if categ.name else ''
                        category_parent_name = categ.parent_id.name.upper() if categ.parent_id.name else ''

                        row = row + 1
                        col = col
                        sheet.write(row, col, category_name, style_specification_data_indigo)
                        sheet.merge_range(row, col + 1, row, col + 5, category_parent_name,
                                          style_specification_data_indigo)

                        header_row = row + 1
                        header_col = col
                        sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                        sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                        sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                        sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                        sheet.write(header_row, header_col + 5, 'Last Purchase Date', style_specification_data_blue)

                        row = row + 1

                        sum_purchase_amount = 0
                        sum_purchase_return = 0
                        sum_qty = 0

                        filtered_product_categ = po_line_id.filtered(
                            lambda
                                line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id)
                        product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            product_po_line = filtered_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            stock_move_ids = self.env['stock.move'].search(
                                [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                            stock_return_id = stock_move_ids.filtered(
                                lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                            product_code = pro.default_code.upper()
                            product_name = pro.name.upper()
                            purchase_amount = sum(product_po_line.mapped('price_total'))
                            purchase_return = sum(stock_return_id.mapped('quantity_done'))
                            quantity = sum(product_po_line.mapped('product_qty'))
                            purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                            sum_qty += quantity
                            sum_purchase_amount += purchase_amount
                            sum_purchase_return += purchase_return

                            row = row + 1
                            col = col
                            sheet.write(row, col, product_code, style_specification_data_white)
                            sheet.write(row, col + 1, product_name, style_specification_data_white)
                            sheet.write(row, col + 2, f"{purchase_amount:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 3, f"{purchase_return:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                            sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                        row = row + 1
                        col = col
                        sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                        sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                        row = row + 1
                        col = col

        if self.group_wise and self.category_wise and self.supplier_wise and po_line_id:
            supplier_mapped = list(set(po_line_id.mapped('partner_id')))
            for sup in supplier_mapped:
                filtered_supplier = po_line_id.filtered(lambda line: line.partner_id.id == sup.id)
                group_mapped = list(set(filtered_supplier.mapped('product_id.product_group')))

                if group_mapped:
                    supplier_code = sup.vendor_code.upper() if sup.vendor_code else ''
                    supplier_name = sup.name.upper() if sup.name else ''

                    row = row + 1
                    col = col
                    sheet.write(row, col, supplier_code, style_specification_data_brown)
                    sheet.merge_range(row, col + 1, row, col + 5, supplier_name, style_specification_data_brown)

                    for gp in group_mapped:
                        group_code = gp.code.upper() if gp.code else ''
                        group_name = gp.name.upper() if gp.name else ''

                        row = row + 1
                        col = col
                        sheet.write(row, col, group_code, style_specification_data_green)
                        sheet.merge_range(row, col + 1, row, col + 5, group_name, style_specification_data_green)

                        filtered_group = po_line_id.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                        category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                        if category_mapped:
                            for categ in category_mapped:

                                category_name = categ.name.upper() if categ.name else ''
                                category_parent_name = categ.parent_id.name.upper() if categ.parent_id.name else ''

                                row = row + 1
                                col = col
                                sheet.write(row, col, category_name, style_specification_data_indigo)
                                sheet.merge_range(row, col + 1, row, col + 5, category_parent_name,
                                                  style_specification_data_indigo)

                                header_row = row + 1
                                header_col = col
                                sheet.write(header_row, header_col, 'Product Code', style_specification_data_blue)
                                sheet.write(header_row, header_col + 1, 'Product Name', style_specification_data_blue)
                                sheet.write(header_row, header_col + 2, 'Purchase (DHS)', style_specification_data_blue)
                                sheet.write(header_row, header_col + 3, 'Return(DHS)', style_specification_data_blue)
                                sheet.write(header_row, header_col + 4, 'Qty', style_specification_data_blue)
                                sheet.write(header_row, header_col + 5, 'Last Purchase Date',
                                            style_specification_data_blue)

                                row = row + 1

                                sum_purchase_amount = 0
                                sum_purchase_return = 0
                                sum_qty = 0

                                filtered_product_categ = po_line_id.filtered(
                                    lambda
                                        line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id and line.partner_id.id == sup.id)
                                product_mapped = list(set(filtered_product_categ.mapped('product_id')))
                                for pro in product_mapped:
                                    product_po_line = filtered_product_categ.filtered(
                                        lambda line: line.product_id.id == pro.id)

                                    stock_move_ids = self.env['stock.move'].search(
                                        [('purchase_line_id', 'in', product_po_line.ids), ('state', '=', 'done')])
                                    stock_return_id = stock_move_ids.filtered(
                                        lambda x: x.picking_type_id.return_picking_type_id.name == 'Returns')

                                    product_code = pro.default_code.upper()
                                    product_name = pro.name.upper()
                                    purchase_amount = sum(product_po_line.mapped('price_total'))
                                    purchase_return = sum(stock_return_id.mapped('quantity_done'))
                                    quantity = sum(product_po_line.mapped('product_qty'))
                                    purchase_date = datetime.strftime(product_po_line[0].date_approve.date(), "%d/%m/%Y")

                                    sum_qty += quantity
                                    sum_purchase_amount += purchase_amount
                                    sum_purchase_return += purchase_return

                                    row = row + 1
                                    col = col
                                    sheet.write(row, col, product_code, style_specification_data_white)
                                    sheet.write(row, col + 1, product_name, style_specification_data_white)
                                    sheet.write(row, col + 2, f"{purchase_amount:.2f}",
                                                style_specification_data_white_right)
                                    sheet.write(row, col + 3, f"{purchase_return:.2f}",
                                                style_specification_data_white_right)
                                    sheet.write(row, col + 4, f"{quantity:.2f}", style_specification_data_white_right)
                                    sheet.write(row, col + 5, purchase_date, style_specification_data_white_right)

                                row = row + 1
                                col = col
                                sheet.write(row, col + 2, f"{sum_purchase_amount:.2f}", style_specifications_yellow)
                                sheet.write(row, col + 3, f"{sum_purchase_return:.2f}", style_specifications_yellow)
                                sheet.write(row, col + 4, f"{sum_qty:.2f}", style_specifications_yellow)

                                row = row + 1
                                col = col
