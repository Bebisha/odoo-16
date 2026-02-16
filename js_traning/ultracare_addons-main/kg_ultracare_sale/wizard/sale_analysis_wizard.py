from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SaleAnalysisWizard(models.TransientModel):
    """Sale Analysis wizard."""

    _name = 'sale.analysis.report.wizard'
    _description = 'Report Wizard'

    date_from = fields.Date()
    date_to = fields.Date()
    currency_id = fields.Many2one('res.currency', string="Currency",
                                  default=lambda self: self.env.company.currency_id.id)
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    customer_wise = fields.Boolean(string="Customer Wise", default=False)
    group_wise = fields.Boolean(string="Group Wise", default=False)
    category_wise = fields.Boolean(string="Category Wise", default=False)

    def button_sale_analysis_report(self):
        if self.date_from > self.date_to:
            raise ValidationError(_('Start Date must be less than End Date'))
        vals = []

        aml_line_id = self.env['account.move.line'].search(
            [('move_id.invoice_date', '>=', self.date_from), ('move_id.invoice_date', '<=', self.date_to),
             ('move_id.state', '=', 'posted'), ('move_id.move_type', '=', 'out_invoice')], order='product_id asc')

        if not self.group_wise and not self.category_wise and not self.customer_wise and aml_line_id:
            product_mapped = aml_line_id.mapped('product_id')
            for pro in product_mapped:
                filtered_invoice_product = aml_line_id.filtered(lambda line: line.product_id.id == pro.id)
                sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                quantity = sum(filtered_invoice_product.mapped('quantity'))
                sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                vart = []
                variance = ''
                if pro.product_template_variant_value_ids:
                    for var in pro.product_template_variant_value_ids:
                        vart.append(var.name)
                        variance = ','.join([str(elem) for elem in vart])

                list_vals = {
                    'product_code': pro.default_code.upper() if pro.default_code else '',
                    'product_name': pro.name.upper(),
                    'sales_amount': sales_amount,
                    'quantity': quantity,
                    'variance': variance,
                    'sale_date': sale_date,
                }
                vals.append(list_vals)

        if not self.group_wise and not self.category_wise and self.customer_wise and aml_line_id:
            customer_mapped = list(set(aml_line_id.mapped('partner_id')))
            for cus in customer_mapped:
                aml_cus_vals = {
                    'customer_code': cus.customer_code.upper() if cus.customer_code else '',
                    'customer_name': cus.name.upper() if cus.name else '',
                    'list_vals': []
                }
                filtered_invoice_customer = aml_line_id.filtered(lambda line: line.partner_id.id == cus.id)
                product_mapped = list(set(filtered_invoice_customer.mapped('product_id')))
                for pro in product_mapped:
                    filtered_invoice_product = filtered_invoice_customer.filtered(
                        lambda line: line.product_id.id == pro.id)
                    sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                    quantity = sum(filtered_invoice_product.mapped('quantity'))
                    sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                    vart = []
                    variance = ''
                    if pro.product_template_variant_value_ids:
                        for var in pro.product_template_variant_value_ids:
                            vart.append(var.name)
                            variance = ','.join([str(elem) for elem in vart])

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper(),
                        'sales_amount': sales_amount,
                        'quantity': quantity,
                        'variance': variance,
                        'sale_date': sale_date,
                    }
                    aml_cus_vals['list_vals'].append(aml_data)
                vals.append(aml_cus_vals)

        if self.group_wise and not self.category_wise and not self.customer_wise and aml_line_id:
            group_mapped = list(set(aml_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                aml_gp_vals = {
                    'group_code': gp.code.upper() if gp.code else '',
                    'group_name': gp.name.upper() if gp.name else '',
                    'list_vals': []
                }
                filtered_invoice_product_group = aml_line_id.filtered(
                    lambda line: line.product_id.product_group.id == gp.id)
                product_mapped = list(set(filtered_invoice_product_group.mapped('product_id')))
                for pro in product_mapped:
                    filtered_invoice_product = filtered_invoice_product_group.filtered(
                        lambda line: line.product_id.id == pro.id)
                    sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                    quantity = sum(filtered_invoice_product.mapped('quantity'))
                    sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                    vart = []
                    variance = ''
                    if pro.product_template_variant_value_ids:
                        for var in pro.product_template_variant_value_ids:
                            vart.append(var.name)
                            variance = ','.join([str(elem) for elem in vart])

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper(),
                        'sales_amount': sales_amount,
                        'quantity': quantity,
                        'variance': variance,
                        'sale_date': sale_date,
                    }
                    aml_gp_vals['list_vals'].append(aml_data)
                vals.append(aml_gp_vals)

        if not self.group_wise and self.category_wise and not self.customer_wise and aml_line_id:
            category_mapped = list(set(aml_line_id.mapped('product_id.categ_id')))
            for categ in category_mapped:
                aml_cate_vals = {
                    'category_name': categ.name.upper() if categ.name else '',
                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                    'list_vals': []
                }
                filtered_invoice_product_categ = aml_line_id.filtered(
                    lambda line: line.product_id.categ_id.id == categ.id)
                product_mapped = list(set(filtered_invoice_product_categ.mapped('product_id')))
                for pro in product_mapped:
                    filtered_invoice_product = filtered_invoice_product_categ.filtered(
                        lambda line: line.product_id.id == pro.id)

                    sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                    quantity = sum(filtered_invoice_product.mapped('quantity'))
                    sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                    vart = []
                    variance = ''
                    if pro.product_template_variant_value_ids:
                        for var in pro.product_template_variant_value_ids:
                            vart.append(var.name)
                            variance = ','.join([str(elem) for elem in vart])

                    aml_data = {
                        'product_code': pro.default_code.upper() if pro.default_code else '',
                        'product_name': pro.name.upper(),
                        'sales_amount': sales_amount,
                        'quantity': quantity,
                        'variance': variance,
                        'sale_date': sale_date,
                    }
                    aml_cate_vals['list_vals'].append(aml_data)
                vals.append(aml_cate_vals)

        if self.group_wise and not self.category_wise and self.customer_wise and aml_line_id:
            customer_mapped = list(set(aml_line_id.mapped('partner_id')))
            for cus in customer_mapped:
                filtered_invoice_customer = aml_line_id.filtered(lambda line: line.partner_id.id == cus.id)
                group_mapped = list(set(filtered_invoice_customer.mapped('product_id.product_group')))
                if group_mapped:
                    aml_cus_vals = {
                        'customer_code': cus.customer_code.upper() if cus.customer_code else '',
                        'customer_name': cus.name.upper() if cus.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'list_vals': []
                        }
                        filtered_invoice_product_group = aml_line_id.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == cus.id)
                        product_mapped = list(set(filtered_invoice_product_group.mapped('product_id')))
                        for pro in product_mapped:
                            filtered_invoice_product = filtered_invoice_product_group.filtered(
                                lambda line: line.product_id.id == pro.id)

                            sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                            quantity = sum(filtered_invoice_product.mapped('quantity'))
                            sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                            vart = []
                            variance = ''
                            if pro.product_template_variant_value_ids:
                                for var in pro.product_template_variant_value_ids:
                                    vart.append(var.name)
                                    variance = ','.join([str(elem) for elem in vart])

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'sales_amount': sales_amount,
                                'quantity': quantity,
                                'variance': variance,
                                'sale_date': sale_date,
                            }
                            aml_gp_vals['list_vals'].append(aml_data)
                        aml_cus_vals['group_vals'].append(aml_gp_vals)
                    vals.append(aml_cus_vals)

        if not self.group_wise and self.category_wise and self.customer_wise and aml_line_id:
            customer_mapped = list(set(aml_line_id.mapped('partner_id')))
            for cus in customer_mapped:
                filtered_invoice_customer = aml_line_id.filtered(lambda line: line.partner_id.id == cus.id)
                category_mapped = list(set(filtered_invoice_customer.mapped('product_id.categ_id')))
                if category_mapped:
                    aml_cus_vals = {
                        'customer_code': cus.customer_code.upper() if cus.customer_code else '',
                        'customer_name': cus.name.upper() if cus.name else '',
                        'categ_vals': []
                    }
                    for categ in category_mapped:
                        aml_cate_vals = {
                            'category_name': categ.name.upper() if categ.name else '',
                            'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                            'list_vals': []
                        }
                        filtered_invoice_product_categ = aml_line_id.filtered(
                            lambda line: line.product_id.categ_id.id == categ.id and line.partner_id.id == cus.id)
                        product_mapped = list(set(filtered_invoice_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            filtered_invoice_product = filtered_invoice_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                            quantity = sum(filtered_invoice_product.mapped('quantity'))
                            sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                            vart = []
                            variance = ''
                            if pro.product_template_variant_value_ids:
                                for var in pro.product_template_variant_value_ids:
                                    vart.append(var.name)
                                    variance = ','.join([str(elem) for elem in vart])

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'sales_amount': sales_amount,
                                'quantity': quantity,
                                'variance': variance,
                                'sale_date': sale_date,
                            }

                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_cus_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_cus_vals)

        if self.group_wise and self.category_wise and not self.customer_wise and aml_line_id:
            group_mapped = list(set(aml_line_id.mapped('product_id.product_group')))
            for gp in group_mapped:
                filtered_group = aml_line_id.filtered(lambda line: line.product_id.product_group.id == gp.id)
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
                        filtered_invoice_product_categ = aml_line_id.filtered(
                            lambda
                                line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id)
                        product_mapped = list(set(filtered_invoice_product_categ.mapped('product_id')))
                        for pro in product_mapped:
                            filtered_invoice_product = filtered_invoice_product_categ.filtered(
                                lambda line: line.product_id.id == pro.id)

                            sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                            quantity = sum(filtered_invoice_product.mapped('quantity'))
                            sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                            vart = []
                            variance = ''
                            if pro.product_template_variant_value_ids:
                                for var in pro.product_template_variant_value_ids:
                                    vart.append(var.name)
                                    variance = ','.join([str(elem) for elem in vart])

                            aml_data = {
                                'product_code': pro.default_code.upper() if pro.default_code else '',
                                'product_name': pro.name.upper() if pro.name else '',
                                'sales_amount': sales_amount,
                                'quantity': quantity,
                                'variance': variance,
                                'sale_date': sale_date,
                            }
                            aml_cate_vals['list_vals'].append(aml_data)
                        aml_gp_vals['categ_vals'].append(aml_cate_vals)
                    vals.append(aml_gp_vals)

        if self.group_wise and self.category_wise and self.customer_wise and aml_line_id:
            customer_mapped = list(set(aml_line_id.mapped('partner_id')))
            for cus in customer_mapped:
                filtered_invoice_customer = aml_line_id.filtered(lambda line: line.partner_id.id == cus.id)
                group_mapped = list(set(filtered_invoice_customer.mapped('product_id.product_group')))
                if group_mapped:
                    aml_cus_vals = {
                        'customer_code': cus.customer_code.upper() if cus.customer_code else '',
                        'customer_name': cus.name.upper() if cus.name else '',
                        'group_vals': []
                    }
                    for gp in group_mapped:
                        aml_gp_vals = {
                            'group_code': gp.code.upper() if gp.code else '',
                            'group_name': gp.name.upper() if gp.name else '',
                            'categ_vals': []
                        }
                        filtered_group = aml_line_id.filtered(
                            lambda line: line.product_id.product_group.id == gp.id and line.partner_id.id == cus.id)
                        category_mapped = list(set(filtered_group.mapped('product_id.categ_id')))
                        if category_mapped:
                            for categ in category_mapped:
                                aml_cate_vals = {
                                    'category_name': categ.name.upper() if categ.name else '',
                                    'category_parent_name': categ.parent_id.name.upper() if categ.parent_id.name else '',
                                    'list_vals': []
                                }
                                filtered_invoice_product_categ = aml_line_id.filtered(
                                    lambda
                                        line: line.product_id.categ_id.id == categ.id and line.product_id.product_group.id == gp.id and line.partner_id.id == cus.id)
                                product_mapped = list(set(filtered_invoice_product_categ.mapped('product_id')))
                                for pro in product_mapped:
                                    filtered_invoice_product = filtered_invoice_product_categ.filtered(
                                        lambda line: line.product_id.id == pro.id)

                                    sales_amount = sum(filtered_invoice_product.mapped('price_subtotal'))
                                    quantity = sum(filtered_invoice_product.mapped('quantity'))
                                    sale_date = filtered_invoice_product[0].sale_line_ids.order_id.date_order

                                    vart = []
                                    variance = ''
                                    if pro.product_template_variant_value_ids:
                                        for var in pro.product_template_variant_value_ids:
                                            vart.append(var.name)
                                            variance = ','.join([str(elem) for elem in vart])

                                    aml_data = {
                                        'product_code': pro.default_code.upper() if pro.default_code else '',
                                        'product_name': pro.name.upper() if pro.name else '',
                                        'sales_amount': sales_amount,
                                        'quantity': quantity,
                                        'variance': variance,
                                        'sale_date': sale_date,
                                    }
                                    aml_cate_vals['list_vals'].append(aml_data)
                                aml_gp_vals['categ_vals'].append(aml_cate_vals)
                            aml_cus_vals['group_vals'].append(aml_gp_vals)
                        vals.append(aml_cus_vals)

        if not vals:
            raise ValidationError(_('No data in this date range'))

        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'currency_id': self.currency_id,
            'company_name': self.company_id.name,
            'company_zip': self.company_id.zip,
            'company_state': self.company_id.state_id.name,
            'company_country': self.company_id.country_id.name,
            'customer_wise': self.customer_wise,
            'group_wise': self.group_wise,
            'category_wise': self.category_wise,
            'values': vals
        }

        return self.env.ref('kg_ultracare_sale.action_sales_analysis_report').with_context(
            landscape=False).report_action(self, data=data)
