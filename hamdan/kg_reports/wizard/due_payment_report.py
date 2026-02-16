# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from base64 import encodebytes
from datetime import datetime
from io import BytesIO
from itertools import groupby
from operator import itemgetter

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class DuePaymentReport(models.TransientModel):
    _name = 'due.payment.report'
    _description = "Due Payment Tenant"

    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)
    property_id = fields.Many2one('property.master', 'Property')

    company_id = fields.Many2one(comodel_name="res.company", default=lambda self: self.env.company, string="Company",
                                 required=True)
    report_type = fields.Selection([
        ('previous_tenant', 'Previous Tenant'),
        ('current_tenant', 'Current Tenant'),
        ('cased_tenant', 'Cased Tenant'),
        ('summary', 'Summary')], string='Report Type', required=True)
    fileout = fields.Binary('File', readonly=True)
    fileout_filename = fields.Char('Filename', readonly=True)
    is_commercial = fields.Boolean("Only Commercial")

    @api.onchange('date_from', 'date_to')
    def onchange_date(self):
        if (self.date_from and self.date_to) and (self.date_from > self.date_to):
            raise ValidationError("Choose a valid period")

    def get_report_line(self):
        property_ids = self.property_id if self.property_id else self.env['property.master'].search([])
        if self.report_type == "current_tenant":
            current_tenant_list = []
            for property_id in property_ids:
                current_tenant_dict = []

                # for current in current_tenant:
                for line in property.unit_line:
                    unit_id = line.product_id
                    month_rent = line.monthly_rent
                    remarks = line.expiry_remarks
                    unit = line.name
                    contract_ids = current_tenant.filtered(lambda x: x.build_id == property)

                    for contract in contract_ids:
                        tenant = contract.customer_id
                        if not self.is_commercial or (self.is_commercial and line.unit_id.unit_cat_id.is_commercial):
                            today = date.today()
                            # invoice_ids = self.env['account.move'].search([
                            #     ('property_contract_id', '=', current.id),
                            #     ('move_type', '=', 'out_invoice')
                            #     , ('payment_state', '=', 'in_payment')])

                            invoice_line_ids = self.env['account.move.line'].search(
                                [('move_type', '=', 'out_invoice'), ('partner_id', '=', tenant.id),
                                 ('product_id', '=', unit_id.id), ('parent_state', '=', 'posted'),
                                 ('move_id.amount_residual', '>', 0),
                                 ])
                            invoice_ids = invoice_line_ids.mapped('move_id')
                            if invoice_ids:
                                current_due = sum(
                                    invoice_ids.filtered(lambda
                                                             x: x.invoice_date_due.month == self.date_to.month and x.invoice_date_due.year == self.date_to.year and x.amount_residual_signed > 0).mapped(
                                        'amount_residual_signed'))
                                prev_due = sum(invoice_ids.filtered(lambda
                                                                        x: x.invoice_date_due.month < self.date_to.month and x.invoice_date_due.year <= self.date_to.year).mapped(
                                    'amount_residual_signed'))
                                total_due = current_due + prev_due
                                percent = total_due / month_rent if month_rent else 0
                                customer_id = tenant.name
                                phone = tenant.phone
                                unit = line.name
                                contract_end = contract.contract_end_date
                                # total_due = sum(invoice_ids.mapped('invoice_line_ids').filtered(
                                #     lambda y: y.product_id.id == unit_id.id).mapped('price_subtotal'))
                                if current_due or prev_due:
                                    current_tenant_dict.append({
                                        'customer_id': customer_id,
                                        'phone': phone,
                                        'contract_end': contract_end,
                                        'month_rent': month_rent,
                                        'current_due': current_due,
                                        'prev_due': prev_due,
                                        'total_due': total_due,
                                        'percent': percent,
                                        'remarks': remarks,
                                        'unit': unit
                                    })
                    if not contract_ids:
                        idmp_invoice_line_ids = self.env['account.move.line'].search(
                            [('move_type', '=', 'out_invoice'),
                             ('product_id', '=', unit_id.id), ('parent_state', '=', 'posted'),
                             ('move_id.amount_residual', '>', 0), ('move_id.rental_status', '=', 'current'),
                             ])
                        idmp_invoice_ids = idmp_invoice_line_ids.mapped('move_id')
                        customer_ids = idmp_invoice_ids.mapped('partner_id')
                        for customer in customer_ids:
                            idmp_current_due = sum(
                                idmp_invoice_ids.filtered(lambda
                                                              x: x.invoice_date_due.month == self.date_to.month and x.invoice_date_due.year == self.date_to.year).mapped(
                                    'amount_residual_signed'))
                            idmp_prev_due = sum(idmp_invoice_ids.filtered(lambda
                                                                              x: x.invoice_date_due.month < self.date_to.month and x.invoice_date_due.year <= self.date_to.year).mapped(
                                'amount_residual_signed'))
                            idmp_total_due = idmp_current_due + idmp_prev_due
                            idmp_percent = idmp_total_due / month_rent if month_rent else 0
                            customer_id = customer.name
                            phone = customer.phone
                            current_tenant_dict.append({
                                'customer_id': customer_id,
                                'phone': phone,
                                'contract_end': '',
                                'month_rent': month_rent,
                                'current_due': idmp_current_due,
                                'prev_due': idmp_prev_due,
                                'total_due': idmp_total_due,
                                'percent': idmp_percent,
                                'remarks': remarks,
                                'unit': unit
                            })
                if current_tenant_dict:
                    current_tenant_list.append({
                        'build_id': property_id.name,
                        'unit': current_tenant_dict

                    })
            return current_tenant_list
        elif self.report_type == 'summary':
            summary_list = []
            previous_domain = [
                ('company_id', '=', self.company_id.id), ('invoice_date_due', '>=', self.date_from),
                ('invoice_date_due', '<=', self.date_to),
                ('move_type', '=', 'out_invoice'), ('rental_status', '=', 'previous'),
                ('payment_state', 'in', ['not_paid', 'partial'])]
            previous_idemp_inv = self.env['account.move'].sudo().search(previous_domain)
            iprevious_idemp_customers = previous_idemp_inv.filtered(lambda x: x.is_idemp_inv == True).mapped(
                'partner_id')

            domain = [
                ('company_id', '=', self.company_id.id), ('invoice_date_due', '>=', self.date_from),
                ('invoice_date_due', '<=', self.date_to),
                ('move_type', '=', 'out_invoice'), ('rental_status', '=', 'cased'),
                ('payment_state', 'in', ['not_paid', 'partial'])]
            idemp_inv = self.env['account.move'].sudo().search(domain)
            idemp_customers = idemp_inv.filtered(lambda x: x.is_idemp_inv == True).mapped('partner_id')
            current_tenant = self.env['property.contract'].search([
                ('is_legal_case', '=', False),
                ('state', '=', 'progres'),
                ('company_id', '=', self.company_id.id)
            ])
            for property in property_id:
                collection = 0
                cased_due = 0
                current_due = 0
                prev_due = 0
                income = 0
                summary_tenant_property = {}
                cased_tenant = self.env['property.contract'].search(
                    [('is_legal_case', '=', True), ('state', '=', 'legal_case'), ('build_id', '=', property.id),
                     ('company_id', '=', self.company_id.id)])
                cased_tenant_customers = cased_tenant.mapped('customer_id')
                partners = list(set(cased_tenant_customers.ids + idemp_customers.ids))
                inv_ids = self.env['account.move.line'].search([('partner_id', 'in', partners),
                                                                ('move_type', '=', 'out_invoice'),
                                                                ('company_id', '=', self.company_id.id),
                                                                ('move_id.amount_residual', '>', 0),
                                                                ('move_id.invoice_date_due', '<=', self.date_to),
                                                                ('parent_state', '=', 'posted')
                                                                ])

                previous_tenant = self.env['property.contract'].search(
                    [('is_legal_case', '=', False), ('state', 'in', ['close', 'done', 'cancel', 'legal_case']),
                     ('build_id', '=', property.id),
                     ('company_id', '=', self.company_id.id)])
                contract_customers = previous_tenant.mapped('customer_id')
                previous_partners = list(set(contract_customers.ids + iprevious_idemp_customers.ids))

                previous_inv_ids = self.env['account.move.line'].search([('partner_id', 'in', previous_partners),
                                                                         ('move_type', '=', 'out_invoice'),
                                                                         ('company_id', '=', self.company_id.id),
                                                                         ('move_id.amount_residual', '>', 0),
                                                                         ('move_id.invoice_date_due', '<=',
                                                                          self.date_to),
                                                                         ('parent_state', '=', 'posted')
                                                                         ])
                revenue_amount = 0
                for unit in property.unit_line:
                    unit_product_id = unit.product_id
                    unit_inv = self.env['account.move.line'].search(
                        [('move_type', '=', 'out_invoice'),
                         ('parent_state', '=', 'posted'),
                         ('invoice_date', '<=', self.date_to),
                         ('invoice_date', '>=', self.date_from),
                         ('product_id', '=', unit_product_id.id),
                         ])
                    if unit_inv:
                        revenue_amount += sum(unit_inv.mapped('price_subtotal'))
                    for partner in partners:
                        invoice_ids = inv_ids.filtered(
                            lambda x: x.product_id == unit_product_id and x.partner_id.id == partner)

                        if invoice_ids:
                            cased_due += sum(invoice_ids.mapped('move_id').filtered(
                                lambda x: x.invoice_date_due <= self.date_to).mapped('amount_residual_signed'))
                    contract_ids = current_tenant.filtered(lambda x: x.build_id == property)
                    for contract in contract_ids:
                        tenant = contract.customer_id
                        if not self.is_commercial or (self.is_commercial and unit.unit_id.unit_cat_id.is_commercial):
                            unit_id = unit.product_id
                            today = date.today()

                            invoice_line_ids = self.env['account.move.line'].search(
                                [('move_type', '=', 'out_invoice'), ('partner_id', '=', tenant.id),
                                 ('product_id', '=', unit_id.id), ('parent_state', '=', 'posted'),
                                 ('move_id.amount_residual', '>', 0),
                                 ])
                            invoice_ids = invoice_line_ids.mapped('move_id')
                            if invoice_ids:
                                current_due += sum(
                                    invoice_ids.filtered(lambda
                                                             x: x.invoice_date_due.month <= self.date_to.month and x.invoice_date_due.year <= self.date_to.year).mapped(
                                        'amount_residual_signed'))

                    if not contract_ids:
                        idmp_invoice_line_ids = self.env['account.move.line'].search(
                            [('move_type', '=', 'out_invoice'),
                             ('product_id', '=', unit_id.id), ('parent_state', '=', 'posted'),
                             ('move_id.amount_residual', '>', 0), ('move_id.rental_status', '=', 'current'),
                             ])
                        idmp_invoice_ids = idmp_invoice_line_ids.mapped('move_id')
                        customer_ids = idmp_invoice_ids.mapped('partner_id')
                        for customer in customer_ids:
                            current_due += sum(
                                idmp_invoice_ids.filtered(lambda
                                                              x: x.invoice_date_due.month == self.date_to.month and x.invoice_date_due.year == self.date_to.year).mapped(
                                    'amount_residual_signed'))

                    for partner in previous_partners:
                        invoice_ids = previous_inv_ids.filtered(
                            lambda x: x.product_id == unit_product_id and x.partner_id.id == partner)
                        if invoice_ids:
                            prev_due += sum(invoice_ids.mapped('move_id').filtered(
                                lambda x: x.invoice_date_due <= self.date_to).mapped('amount_residual_signed'))

                if property.name not in summary_tenant_property:
                    summary_tenant_property = {
                        property.name: {
                            'income': revenue_amount,
                            'collection': collection,
                            'current_due': current_due,
                            'prev_due': previous_due,
                            'cased_due': cased_due,
                        },
                        'build_id': property.name,
                        'income': revenue_amount,
                        'collection': collection,
                        'current_due': current_due,
                        'prev_due': prev_due,
                        'cased_due': cased_due,
                    }
                    summary_list.append(summary_tenant_property)

                else:
                    summary_tenant_property[property.name]['income'] = income
                    summary_tenant_property[property.name]['collection'] = collection
                    summary_tenant_property[property.name]['current_due'] = current_due
                    summary_tenant_property[property.name]['prev_due'] = prev_due
                    summary_tenant_property[property.name]['cased_due'] = cased_due
                    summary_tenant_property['income'] = income
                    summary_tenant_property['collection'] = collection
                    summary_tenant_property['current_due'] = current_due
                    summary_tenant_property['prev_due'] = prev_due
                    summary_tenant_property['cased_due'] = cased_due
            return summary_list
        elif self.report_type == 'previous_tenant':
            previous_tenant_list = []
            for property_id in property_ids:
                previous_tenant_dict = []
                for line in property_id.unit_line:
                    invoice_line_ids = self.env['account.move.line'].search(
                        [('move_type', '=', 'out_invoice'),
                         ('product_id', 'in', line.product_id.ids), ('parent_state', '=', 'posted'),
                         ('move_id.amount_residual', '>', 0),
                         ])
                    inv_ids = invoice_line_ids.mapped('move_id')
                    previous_tenant_inv_ids = inv_ids.filtered(lambda x: (x.property_contract_id and x.property_contract_id.state in [
                                                                              'progres', 'close', 'done', 'cancel','closed']) or x.rental_status in ['previous', 'current'])
                    current_due_ids = previous_tenant_inv_ids.filtered(lambda x: (x.invoice_date_due >= self.date_from and x.invoice_date_due <= self.date_to and
                                   ((x.property_contract_id and x.property_contract_id.state in [
                                       'progres']) or x.rental_status in ['current']))).ids
                    tenant_ids = previous_tenant_inv_ids.mapped('partner_id')
                    for tenant_id in tenant_ids:
                        tenant_inv_ids = previous_tenant_inv_ids.filtered(lambda y: y.partner_id == tenant_id)
                        prev_due = sum(tenant_inv_ids.filtered(lambda x: x.id not in current_due_ids and x.invoice_date_due <= self.date_from and  ((x.property_contract_id and x.property_contract_id.state in ['close','done','cancel','closed'])or x.rental_status in ['previous'])).mapped(
                            'amount_residual_signed'))
                        print(tenant_inv_ids.filtered(lambda x: x.id not in current_due_ids and x.invoice_date_due <= self.date_from and  ((x.property_contract_id and x.property_contract_id.state in ['close','done','cancel','closed'])or x.rental_status in ['previous'])).mapped('name'),"pppprrrrrvvvvv")
                        total_due = prev_due
                        month_rent = line.monthly_rent
                        percent = total_due / month_rent if month_rent else 0
                        customer_id = tenant_id.name
                        phone = tenant_id.phone
                        unit = line.name
                        remarks = line.expiry_remarks
                        if total_due:
                            previous_tenant_dict.append(
                                {
                                    'customer_id': customer_id,
                                    'phone': phone,
                                    'month_rent': month_rent,
                                    'prev_due': prev_due,
                                    'total_due': prev_due,
                                    'percent': percent,
                                    'remarks': remarks,
                                    'unit': unit
                                })
                if previous_tenant_dict:
                    previous_tenant_list.append({
                        'build_id': property_id.name,
                        'unit': previous_tenant_dict

                    })
            return previous_tenant_list

        elif self.report_type == 'cased_tenant':
            cased_tenant_list = []
            for property_id in property_ids:
                cased_tenant_dict = []
                for line in property_id.unit_line:
                    invoice_line_ids = self.env['account.move.line'].search(
                        [('move_type', '=', 'out_invoice'),
                         ('product_id', 'in', line.product_id.ids), ('parent_state', '=', 'posted'),
                         ('move_id.amount_residual', '>', 0),
                         ])
                    inv_ids = invoice_line_ids.mapped('move_id')
                    current_tenant_inv_ids = inv_ids.filtered(lambda
                                                                  x: (
                                                                             x.property_contract_id and x.property_contract_id.state == 'legal_case') or x.rental_status == 'cased')
                    tenant_ids = current_tenant_inv_ids.mapped('partner_id')
                    for tenant_id in tenant_ids:
                        tenant_inv_ids = current_tenant_inv_ids.filtered(lambda y: y.partner_id == tenant_id)
                        total_due = sum(tenant_inv_ids.filtered(lambda x: x.invoice_date_due >= self.date_from and x.invoice_date_due <= self.date_to).mapped(
                            'amount_residual_signed'))
                        month_rent = line.monthly_rent
                        percent = total_due / month_rent if month_rent else 0
                        customer_id = tenant_id.name
                        phone = tenant_id.phone
                        unit = line.name
                        remarks = line.expiry_remarks
                        if total_due:
                            cased_tenant_dict.append(
                                {
                                    'customer_id': customer_id,
                                    'phone': phone,
                                    # 'contract_end': contract_end,
                                    # 'actual_contract_end': actual_contract_end,
                                    'month_rent': month_rent,
                                    # 'prev_due': prev_due,
                                    'total_due': total_due,
                                    'percent': percent,
                                    'remarks': remarks,
                                    'unit': unit
                                })
                if cased_tenant_dict:
                    cased_tenant_list.append({
                        'build_id': property_id.name,
                        'unit': cased_tenant_dict

                    })
            return cased_tenant_list

    def get_idemp_data(self):
        invoice_data = []
        domain = [
            ('company_id', '=', self.company_id.id), ('invoice_date_due', '>=', self.date_from),
            ('invoice_date_due', '<=', self.date_to),
            ('move_type', '=', 'out_invoice'), ('payment_state', 'in', ['not_paid', 'partial'])]
        if self.report_type == 'current_tenant':
            domain.append(('rental_status', '=', 'current'), )
        if self.report_type == 'cased_tenant':
            domain.append(('rental_status', '=', 'cased'), )
        if self.report_type == 'previous_tenant':
            domain.append(('rental_status', '=', 'previous'), )
        idemp_inv = self.env['account.move'].sudo().search(domain)
        for inv in idemp_inv:
            if inv.is_idemp_inv:
                for line in inv.invoice_line_ids:
                    invoice_data.append({
                        'invoice': inv,
                        'line_name': line.name,
                        'property_name': line.name,
                        'amount_residual': inv.amount_residual_signed
                    })

        invoice_data.sort(key=itemgetter('line_name'))

        grouped_invoices = {}
        for key, group in groupby(invoice_data, key=itemgetter('line_name')):
            grouped_invoices[key] = list(group)

        idemp_inv_list = []
        for property_name, invoices in grouped_invoices.items():
            property_dict = {
                'property_name': property_name,
                'invoices': []
            }
            for item in invoices:
                inv = item['invoice']
                if inv.invoice_line_ids.product_id.id == False:
                    property_dict['invoices'].append({
                        'invoice': inv.name,
                        'customer_id': inv.partner_id.name,
                        'phone': inv.partner_id.phone,
                        'contract_end': '',
                        'month_rent': inv.invoice_line_ids.price_subtotal,
                        'current_due': inv.amount_residual_signed,
                        'remarks': 'remarks',

                    })
            idemp_inv_list.append(property_dict)
        return idemp_inv_list

    def print_pdf(self):
        if self.report_type == "current_tenant":
            current_tenant_list = self.get_report_line()
            data = {
                'form': self.read()[0],
                'current_tenant_list': current_tenant_list,
                'report_type': self.report_type,
                # 'idemp_inv': self.get_idemp_data()

            }
        elif self.report_type == 'summary':
            summary_list = self.get_report_line()

            data = {
                'form': self.read()[0],
                'summary_list': summary_list,
                'report_type': self.report_type

            }
        elif self.report_type == 'previous_tenant':
            previous_tenant_list = self.get_report_line()
            data = {
                'form': self.read()[0],
                'previous_tenant_list': previous_tenant_list,
                'report_type': self.report_type,
                # 'idemp_inv': self.get_idemp_data()

            }
        elif self.report_type == 'cased_tenant':
            cased_tenant_list = self.get_report_line()
            data = {
                'form': self.read()[0],
                'cased_tenant_list': cased_tenant_list,
                'report_type': self.report_type,
                # 'idemp_inv': self.get_idemp_data()

            }
        return self.env.ref('kg_reports.action_due_payment_report').report_action(self, data=data)

    def generate_xlsx_report(self, workbook, data=None, objs=None):
        sheet = workbook.add_worksheet('Due Payment Report')
        heading = workbook.add_format(
            {'bold': True, 'font_size': 16, 'valign': 'vcenter', 'align': 'center'})
        align_center = workbook.add_format(
            {'border': 2, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})
        head_align = workbook.add_format(
            {'border': 2, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})
        align_right = workbook.add_format(
            {"num_format": "0.000", 'border': 2, 'font_size': 10, 'valign': 'vcenter', 'align': 'right'})
        align_left = workbook.add_format(
            {'border': 2, 'font_size': 10, 'valign': 'vcenter', 'align': 'left'})
        total_align = workbook.add_format(
            {"num_format": "0.000", 'border': 2, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'right'})
        total_align_middle = workbook.add_format(
            {"num_format": "0.000", 'border': 2, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})
        no_entries = workbook.add_format(
            {'bold': True, 'font_size': 10, 'valign': 'vcenter'})
        percent = workbook.add_format(
            {"num_format": "0.00", 'border': 2, 'bold': True, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})
        percent_in_prev = workbook.add_format(
            {"num_format": "0.0", 'border': 2, 'font_size': 10, 'valign': 'vcenter', 'align': 'center'})

        if self.report_type == "current_tenant":
            sheet.set_row(1, 20)
            sheet.set_row(2, 20)
            sheet.set_row(3, 18)
            sheet.set_column(0, 0, 5)
            sheet.set_column(1, 1, 7)
            sheet.set_column(2, 2, 13)
            sheet.set_column(3, 3, 25)
            sheet.set_column(4, 4, 15)
            sheet.set_column(5, 5, 15)
            sheet.set_column(6, 6, 15)
            sheet.set_column(7, 7, 15)
            sheet.set_column(8, 8, 15)
            sheet.set_column(9, 9, 15)
            sheet.set_column(11, 11, 20)
            sheet.merge_range('B2:M3', "Due Payment Report  -  Current Tenant", heading)
            sheet.merge_range('B5:G5', '%s' % (self.date_from.strftime('%b-%Y')), head_align)
            sheet.merge_range('H5:M5', '%s' % (self.date_to.strftime('%b-%Y')), head_align)
            lines = self.get_report_line()
            # idemp_inv_list = self.get_idemp_data()
            row = 6
            col = 1
            if lines:
                for line in lines:
                    sheet.merge_range(row, col, row, col + 5, "Active Main Unit", head_align)
                    sheet.merge_range(row, col + 6, row, col + 11, line['build_id'], head_align)
                    sheet.write(row + 1, col, "Sl. No.", head_align)
                    sheet.write(row + 1, col + 1, "Unit Name", head_align)
                    sheet.merge_range(row + 1, col + 2, row + 1, col + 3, "Current Tenant", head_align)
                    sheet.write(row + 1, col + 4, "Contract End", head_align)
                    sheet.write(row + 1, col + 5, "Monthly Rent", head_align)
                    sheet.write(row + 1, col + 6, "Current  Due", head_align)
                    sheet.write(row + 1, col + 7, "Previous Due", head_align)
                    sheet.merge_range(row + 1, col + 8, row + 1, col + 9, "Total Due", head_align)
                    sheet.merge_range(row + 1, col + 10, row + 1, col + 11, "Remarks", head_align)
                    total_current_due = 0
                    total_previous_due = 0
                    due_total = 0

                    count = 0
                    for unit_line in line['unit']:
                        count += 1
                        contract_end = unit_line['contract_end']
                        if contract_end:
                            contract_end = unit_line['contract_end'].strftime("%d-%b-%Y")

                        sheet.write(row + 2, col, count, align_center)
                        sheet.write(row + 2, col + 1, unit_line['unit'], align_center)
                        sheet.write(row + 2, col + 2, unit_line['customer_id'], align_left)
                        sheet.write(row + 2, col + 3, unit_line['phone'] or '', align_center)
                        sheet.write(row + 2, col + 4, contract_end or '', align_center)
                        sheet.write(row + 2, col + 5, unit_line['month_rent'] or '', align_right)
                        sheet.write(row + 2, col + 6, unit_line['current_due'] or '', align_right)
                        total_current_due += unit_line['current_due']

                        sheet.write(row + 2, col + 7, unit_line['prev_due'] or '', align_right)
                        total_previous_due += unit_line['prev_due']

                        sheet.write(row + 2, col + 8, unit_line['total_due'] or '', align_right)
                        due_total += unit_line['total_due']
                        sheet.write(row + 2, col + 9, unit_line['percent'] or '', align_center)
                        sheet.merge_range(row + 2, col + 10, row + 2, col + 11, unit_line['remarks'], align_left)
                        row += 1
                    sheet.set_row(row + 3, 25)
                    sheet.merge_range(row + 3, col, row + 3, col + 5, "F  I  N  A  L     T  O  T  A  L ", head_align)
                    sheet.write(row + 3, col + 6, total_current_due, total_align)
                    sheet.write(row + 3, col + 7, total_previous_due, total_align)
                    sheet.write(row + 3, col + 8, due_total, total_align)
                    row += 6

            if not lines:
                sheet.merge_range('B7:M7', "Property doesn't have any entries", no_entries)
        elif self.report_type == 'summary':
            sheet.merge_range('B2:I3', "Due Payment Report  -  Summary", heading)
            sheet.merge_range('B5:E5', '%s' % (self.date_from.strftime('%b-%Y')), head_align)
            sheet.merge_range('F5:I5', '%s' % (self.date_to.strftime('%b-%Y')), head_align)
            lines = self.get_report_line()
            if lines:
                sheet.set_column(0, 0, 5)
                sheet.set_column(1, 1, 7)
                sheet.set_column(2, 2, 20)
                sheet.set_column(3, 3, 15)
                sheet.set_column(4, 4, 15)
                sheet.set_column(5, 5, 15)
                sheet.set_column(6, 6, 15)
                sheet.set_column(7, 7, 15)
                sheet.set_column(8, 8, 15)

                row = 7
                col = 1
                count = 0
                total_income = 0
                total_collection = 0
                total_current_due = 0
                total_prev_due = 0
                total_cased_due = 0
                for line in lines:
                    count += 1
                    sheet.write('B7', "Sl. No.", head_align)
                    sheet.merge_range('C7:D7', "Main Unit Name", head_align)
                    sheet.write('E7', "Income", head_align)
                    sheet.write('F7', "Collection", head_align)
                    sheet.write('G7', "Current HTG Due", head_align)
                    sheet.write('H7', "Previous HTG Due", head_align)
                    sheet.write('I7', "Cased Due", head_align)

                    sheet.write(row, col, count, align_center)
                    sheet.merge_range(row, col + 1, row, col + 2, line['build_id'], align_left)
                    sheet.write(row, col + 3, line['income'] or '', align_right)
                    total_income += line['income']
                    sheet.write(row, col + 4, line['collection'] or '', align_right)
                    total_collection += line['collection']

                    sheet.write(row, col + 5, line['current_due'] or '', align_right)
                    total_current_due += line['current_due']

                    sheet.write(row, col + 6, line['prev_due'] or '', align_right)
                    total_prev_due += line['prev_due']

                    sheet.write(row, col + 7, line['cased_due'] or '', align_right)
                    total_cased_due += line['cased_due']
                    row += 1
                sheet.merge_range(row, col, row, col + 2, "TOTAL", head_align)
                sheet.write(row, col + 3, total_income or '', total_align)
                sheet.write(row, col + 4, total_collection or '', total_align)
                sheet.write(row, col + 5, total_current_due or '', total_align)
                sheet.write(row, col + 6, total_prev_due or '', total_align)
                sheet.write(row, col + 7, total_cased_due or '', total_align)
                sheet.merge_range(row + 1, col, row + 1, col + 2, "PERCENTAGE", head_align)
                if total_income != 0:
                    sheet.write(row + 1, col + 3, ((total_income / total_income) * 100) or '', percent)
                    sheet.write(row + 1, col + 4, ((total_collection / total_income) * 100) or '', percent)
                    sheet.write(row + 1, col + 5, ((total_current_due / total_income) * 100) or '', percent)
                    sheet.write(row + 1, col + 6, ((total_prev_due / total_income) * 100) or '', percent)
                    sheet.write(row + 1, col + 7, ((total_cased_due / total_income) * 100) or '', percent)
                else:
                    sheet.write(row + 1, col + 3, 0, percent)
                    sheet.write(row + 1, col + 4, 0, percent)
                    sheet.write(row + 1, col + 5, 0, percent)
                    sheet.write(row + 1, col + 6, 0, percent)
                    sheet.write(row + 1, col + 7, 0, percent)
            else:
                sheet.merge_range('B7:M7', "Property doesn't have any entries", no_entries)
        elif self.report_type == 'previous_tenant':
            sheet.set_column(0, 0, 3)
            sheet.set_row(1, 20)
            sheet.set_row(2, 20)
            sheet.set_row(3, 18)
            sheet.set_row(4, 30)
            sheet.set_column(1, 1, 7)
            sheet.set_column(2, 2, 15)
            sheet.set_column(3, 3, 30)
            sheet.set_column(4, 4, 15)
            sheet.set_column(5, 5, 15)
            sheet.set_column(6, 6, 15)
            sheet.set_column(7, 7, 15)
            sheet.set_column(8, 8, 15)
            sheet.set_column(10, 10, 30)

            sheet.merge_range('B2:J3', "Due Payment Report  -  Previous Tenant", heading)
            sheet.merge_range('B5:F5', '%s' % (self.date_from.strftime('%b-%Y')), head_align)
            sheet.merge_range('G5:J5', '%s' % (self.date_to.strftime('%b-%Y')), head_align)
            row = 6
            col = 1

            lines = self.get_report_line()
            # idemp_inv_list = self.get_idemp_data()
            if lines:
                for line in lines:
                    sheet.set_row(row, 30)
                    sheet.set_row(row + 1, 25)
                    sheet.merge_range(row, col, row, col + 4, "Active Main Unit", head_align)
                    sheet.merge_range(row, col + 5, row, col + 8, line['build_id'], head_align)
                    sheet.write(row + 1, col, "Sl. No.", head_align)
                    sheet.write(row + 1, col + 1, "Unit Name", head_align)
                    sheet.merge_range(row + 1, col + 2, row + 1, col + 3, "Previous Tenant", head_align)
                    # sheet.write(row + 1, col + 4, "Contract End", head_align)
                    # sheet.write(row + 1, col + 5, "Actual Contract End", head_align)
                    sheet.write(row + 1, col + 4, "Monthly Rent", head_align)
                    sheet.write(row + 1, col + 5, "Total Due", head_align)
                    sheet.write(row + 1, col + 6, "Percentage", head_align)
                    sheet.merge_range(row + 1, col + 7, row + 1, col + 8, "Remarks", head_align)
                    count = 0
                    total = 0
                    for unit_line in line['unit']:
                        count += 1

                        sheet.write(row + 2, col, count, align_center)
                        sheet.write(row + 2, col + 1, unit_line['unit'], align_center)
                        sheet.write(row + 2, col + 2, unit_line['customer_id'], align_left)
                        sheet.write(row + 2, col + 3, unit_line['phone'] or '', align_center)
                        # sheet.write(row + 2, col + 4, contract_end or '', align_center)
                        # sheet.write(row + 2, col + 5, actual_contract_end or '', align_center)
                        sheet.write(row + 2, col + 4, unit_line['month_rent'] or '', align_right)
                        sheet.write(row + 2, col + 5, unit_line['total_due'] or '', align_right)
                        total += unit_line['total_due']
                        sheet.write(row + 2, col + 6, unit_line['percent'] or '', percent_in_prev)
                        sheet.merge_range(row + 2, col + 7, row + 2, col + 8, unit_line['remarks'], align_left)
                        row += 1
                    sheet.set_row(row + 2, 30)
                    sheet.merge_range(row + 2, col, row + 2, col + 4, "F  I  N  A  L     T  O  T  A  L  ", head_align)
                    sheet.merge_range(row + 2, col + 5, row + 2, col + 8, total, total_align_middle)
                    row += 6

            if not lines:
                sheet.merge_range('B7:M7', "Property doesn't have any entries", no_entries)
        elif self.report_type == 'cased_tenant':
            sheet.set_column(0, 0, 3)
            sheet.set_row(1, 20)
            sheet.set_row(2, 20)
            sheet.set_row(3, 18)
            sheet.set_row(4, 30)
            sheet.set_column(1, 1, 7)
            sheet.set_column(2, 2, 15)
            sheet.set_column(3, 3, 30)
            sheet.set_column(4, 4, 15)
            sheet.set_column(5, 5, 15)
            sheet.set_column(6, 6, 15)
            sheet.set_column(7, 7, 15)
            sheet.set_column(8, 8, 15)
            sheet.set_column(10, 10, 30)

            sheet.merge_range('B2:J3', "Due Payment Report  -  Cased Tenant", heading)
            sheet.merge_range('B5:F5', '%s' % (self.date_from.strftime('%b-%Y')), head_align)
            sheet.merge_range('G5:J5', '%s' % (self.date_to.strftime('%b-%Y')), head_align)
            row = 6
            col = 1

            lines = self.get_report_line()

            if lines:
                for line in lines:
                    sheet.set_row(row, 30)
                    sheet.set_row(row + 1, 25)
                    sheet.merge_range(row, col, row, col + 4, "Active Main Unit", head_align)
                    sheet.merge_range(row, col + 5, row, col + 8, line['build_id'], head_align)
                    sheet.write(row + 1, col, "Sl. No.", head_align)
                    sheet.write(row + 1, col + 1, "Unit Name", head_align)
                    sheet.merge_range(row + 1, col + 2, row + 1, col + 3, "Previous Tenant", head_align)
                    # sheet.write(row + 1, col + 4, "Contract End", head_align)
                    # sheet.write(row + 1, col + 5, "Actual Contract End", head_align)
                    sheet.write(row + 1, col + 4, "Monthly Rent", head_align)
                    sheet.merge_range(row + 1, col + 5, row + 1, col + 6, "Total Due", head_align)
                    sheet.merge_range(row + 1, col + 7, row + 1, col + 8, "Remarks", head_align)
                    count = 0
                    total = 0
                    for unit_line in line['unit']:
                        count += 1

                        sheet.write(row + 2, col, count, align_center)
                        sheet.write(row + 2, col + 1, unit_line['unit'], align_center)
                        sheet.write(row + 2, col + 2, unit_line['customer_id'], align_left)
                        sheet.write(row + 2, col + 3, unit_line['phone'] or '', align_center)
                        # sheet.write(row + 2, col + 4, contract_end or '', align_center)
                        # sheet.write(row + 2, col + 5, actual_contract_end or '', align_center)
                        sheet.write(row + 2, col + 4, unit_line['month_rent'] or '', align_right)
                        sheet.write(row + 2, col + 5, unit_line['total_due'] or '', align_right)
                        total += unit_line['total_due']
                        sheet.write(row + 2, col + 6, unit_line['percent'] or '', percent_in_prev)
                        sheet.merge_range(row + 2, col + 7, row + 2, col + 8, unit_line['remarks'], align_left)
                        row += 1
                    sheet.set_row(row + 2, 30)
                    sheet.merge_range(row + 2, col, row + 2, col + 4, "F  I  N  A  L     T  O  T  A  L  ", head_align)
                    sheet.merge_range(row + 2, col + 5, row + 2, col + 6, total, total_align)
                    row += 6
            if not lines:
                sheet.merge_range('B7:M7', "Property doesn't have any entries", no_entries)

    def print_xlsx(self):
        active_ids_tmp = self.env.context.get('active_ids')
        active_model = self.env.context.get('active_model')
        data = {

            'form': self.read()[0],
            'ids': active_ids_tmp,
            'context': {'active_model': active_model},
        }

        file_io = BytesIO()
        workbook = xlsxwriter.Workbook(file_io)

        self.generate_xlsx_report(workbook, data=data)

        workbook.close()
        fout = encodebytes(file_io.getvalue())
        report_type = dict(self.fields_get(allfields=['report_type'])['report_type']['selection'])[
            self.report_type]
        datetime_string = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = 'Due Payment Report - %s' % report_type
        filename = '%s_%s' % (report_name, datetime_string)
        self.write({'fileout': fout, 'fileout_filename': filename})
        file_io.close()
        filename += '%2Exlsx'

        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': 'web/content/?model=' + self._name + '&id=' + str(
                self.id) + '&field=fileout&download=true&filename=' + filename,
        }
