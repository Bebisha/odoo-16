from odoo import models, fields, api
from odoo import exceptions, _
from odoo.exceptions import Warning
from odoo.exceptions import Warning, UserError, ValidationError


class UtilityInvoiceWizard(models.TransientModel):
    _name = 'utility.invoice.wizard'
    _description = 'utility.invoice.wizard'

    from_date = fields.Date('Date From')
    wiz_line = fields.One2many('utility.invoice.wizard.line', 'wiz_id', string='Wiz Line', )
    to_date = fields.Date('Date To')

    def search_invoice(self):
        from_date = self.from_date
        to_date = self.to_date
        utility_lines = self.env['property.utility.line'].search(
            [('to_date', '>=', from_date), ('to_date', '<=', to_date), ('state', '=', 'draft')])
        for utility in utility_lines:
            unit_id = self.env['property.unit'].search([('product_id', '=', utility.type_id.product_id.id)]).id
            contract_obj = self.env['property.cont.unit'].search([('unit_id', '=', unit_id)])
            if not contract_obj:
                raise UserError("No results found")
            contract_obj = contract_obj[0].cont_id
            property_id = contract_obj.build_id and contract_obj.build_id.id
            customer_id = contract_obj.customer_id and contract_obj.customer_id.id
            p_account_id = contract_obj.customer_id and contract_obj.customer_id.property_account_receivable_id and contract_obj.customer_id.property_account_receivable_id.id
            analytic_id = contract_obj.analytic_id and contract_obj.analytic_id.id
            account_id = utility.type_id.account_id and utility.type_id.account_id.id
            journal_id = utility.type_id.journal_id and utility.type_id.journal_id.id
            self.env['utility.invoice.wizard.line'].create(
                {
                    'wiz_id': self.id,
                    'journal_id': journal_id,
                    'analytic_id': analytic_id,
                    'customer_id': customer_id,
                    'product_id': utility.type_id.product_id.id,
                    'qty': utility.qty,
                    'property_id': property_id,
                    'admin_charge': utility.admin_charge,
                    'unit_price': utility.unit_price,
                    'from_date': utility.from_date,
                    'to_date': utility.to_date,
                    'utility_line_id': utility.id})
        return {
            'name': _('Utility Invoice'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'utility.invoice.wizard',
            'res_id': self.id,
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def generate_invoice(self):
        customer_ids = []
        utility_line_ids = []
        wiz_line = self.wiz_line
        if not wiz_line:
            raise ValidationError("nothing to generate")
        for wiz in wiz_line:
            customer_ids.append(wiz.customer_id and wiz.customer_id.id)
            utility_line_ids.append(wiz.utility_line_id and wiz.utility_line_id.id)
        customer_ids = list(set(customer_ids))
        for cust in customer_ids:
            partner_id = False
            journal_id = False
            p_account_id = False
            invoice_line_vals = []
            utility_line_id = False
            line_ids = self.env['utility.invoice.wizard.line'].search(
                [('customer_id', '=', cust), ('wiz_id', '=', self.id)])
            if line_ids:
                for line in line_ids:
                    partner_id = cust
                    journal_id = line.journal_id and line.journal_id.id
                    cust_obj = self.env['res.partner'].browse(partner_id)
                    invoice_line_vals.append((0, 0, {
                        'product_id': line.product_id and line.product_id.id,
                        'quantity': line.qty, 'price_unit': line.unit_price,
                    }))
                    if line.admin_charge > 0:
                        admincharges_product_id = line.utility_line_id.type_id.product_id and line.utility_line_id.type_id.product_id.id or False
                        if not admincharges_product_id:
                            raise ValidationError("pls set admin charges in settings")
                        property_account_income_id = self.env['product.product'].browse(
                            admincharges_product_id).property_account_income_id and self.env['product.product'].browse(
                            admincharges_product_id).property_account_income_id.id

                        if not property_account_income_id:
                            raise ValidationError("pls set admin income account")
                        invoice_line_vals.append((0, 0, {
                            'product_id': admincharges_product_id, 'quantity': 1,
                            'price_unit': line.admin_charge,
                        }))
                    p_account_id = cust_obj.property_account_receivable_id and cust_obj.property_account_receivable_id.id
                    utility_line_id = line.utility_line_id
                vals = {
                    'partner_id': partner_id,
                    'journal_id': journal_id,
                    'invoice_line_ids': invoice_line_vals,
                }
                self.env['account.move'].create(vals)
        for utility in self.env['property.utility.line'].browse(utility_line_ids):
            utility.state = 'post'


class UtilityInvoiceWizardLine(models.TransientModel):
    _name = 'utility.invoice.wizard.line'
    _description = 'utility.invoice.wizard.line'

    wiz_id = fields.Many2one('utility.invoice.wizard', string='Wizard')
    from_date = fields.Date('Date From')
    account_id = fields.Many2one('account.account', string='Acoount')
    to_date = fields.Date('Date To')
    product_id = fields.Many2one('product.product', string='Product')
    customer_id = fields.Many2one('res.partner', string='Customer')
    analytic_id = fields.Many2one('account.analytic.account', string='Analytic')
    qty = fields.Float('Qty')
    unit_price = fields.Float('Price Unit')
    admin_charge = fields.Float('Admin Charge')
    property_id = fields.Many2one('property.master', string='Property')
    journal_id = fields.Many2one('account.journal', string='Journal')
    utility_line_id = fields.Many2one('property.utility.line', string='Utility Line')
