from datetime import datetime

from dateutil.relativedelta import relativedelta

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DependentRenewal(models.Model):
    _name = 'dependent.renewal'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Dependent Membership Renewal'
    _rec_name = 'partner_id'

    partner_id = fields.Many2one(
        'res.partner',
        string='Main Member',
        required=True,
        domain=[('status', '=', 'active'),('dependent_type', '=', 'main')]
    )
    membership_type_id = fields.Many2one(related='partner_id.membership_type_id' ,string='Membership Type')
    dependent_ids = fields.Many2many('res.partner', string='Dependents')
    product_line_ids_dep = fields.One2many('dependent.products.line', 'dependent_renewal_id', string='Membership Products')
    sale_id = fields.Many2one('sale.order', string='Sale Order')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('invoiced', 'Invoiced')
    ], default='draft')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        self.product_line_ids_dep = [(5, 0, 0)]
        self.dependent_ids = [(5, 0, 0)]
        if self.partner_id:
            self.dependent_ids = [(6, 0, self.partner_id.child_ids.filtered(lambda c: c.active and c.status == 'sexpire'and c.dependent_type not in ['wife','husband']).ids)]
            return {
                'domain': {
                    'dependent_ids': [('id', 'in', self.partner_id.child_ids.filtered(lambda c: c.active and c.status == 'sexpire' and c.dependent_type not in ['wife','husband']).ids)]
                }
            }

    def action_create_proforma(self):
        self.ensure_one()

        sale_order_lines = []
        grouped_lines = {}

        for line in self.product_line_ids_dep:
            if not line.product_id or not line.dependent_id:
                raise UserError(_("Each line must have a product and dependent."))

            product_template = line.product_id  # product.template
            product_variant = product_template.product_variant_id

            if not product_variant:
                raise UserError(_("Product template %s has no variant.") % product_template.name)

            is_both = product_template.is_both
            price = line.price_unit

            # Grouping key depends on whether to merge or not
            key = (product_template.id, price, is_both)

            if key not in grouped_lines:
                grouped_lines[key] = {
                    'template': product_template,
                    'variant': product_variant,
                    'price_unit': price,
                    'dependent_ids': [],
                }

            grouped_lines[key]['dependent_ids'].append(line.dependent_id.id)

        for key, data in grouped_lines.items():
            is_both = key[2]
            dependents = data['dependent_ids']
            if is_both:
                # Merge into one line, qty = 1
                sale_order_lines.append((0, 0, {
                    'name': data['template'].name,
                    'product_template_id': data['template'].id,
                    'product_id': data['variant'].id,
                    'product_uom_qty': 1,
                    'product_uom': data['variant'].uom_id.id,
                    'price_unit': data['price_unit'],
                    'member_ids': [(6, 0, dependents)],
                }))
            else:
                # Create 1 line with increased quantity, add all members
                sale_order_lines.append((0, 0, {
                    'name': data['template'].name,
                    'product_template_id': data['template'].id,
                    'product_id': data['variant'].id,
                    'product_uom_qty': len(dependents),
                    'product_uom': data['variant'].uom_id.id,
                    'price_unit': data['price_unit'],
                    'member_ids': [(6, 0, dependents)],
                }))

        if not sale_order_lines:
            raise UserError(_("No valid product lines to create Sale Order."))

        sale_order = self.env['sale.order'].sudo().create({
            'partner_id': self.partner_id.id,
            'dep_renewal_id': self.id,
            'order_line': sale_order_lines,
        })

        self.write({
            'state': 'confirm',
            'sale_id': sale_order.id,
        })

    def action_create_invoice_and_pay(self):
        self.ensure_one()

        if not self.sale_id:
            raise UserError("No sale order found.")

        # Ensure the order is confirmed
        if self.sale_id.state != 'sale':
            self.sale_id.action_confirm()

        if not self.sale_id.order_line:
            raise UserError("Sale Order has no lines to invoice.")

        # Force delivered qty = ordered qty
        for line in self.sale_id.order_line:
            if line.product_id.invoice_policy == 'delivery' and not line.qty_delivered:
                line.qty_delivered = line.product_uom_qty

        # Create and post invoice
        invoice = self.sale_id._create_invoices()
        # invoice.action_post()

        # Check if there are existing payments for the invoice
        # existing_payments = self.env['account.payment'].search([
        #     ('invoice_ids', 'in', invoice.ids),
        #     ('state', 'in', ['posted', 'sent'])
        # ])

        # Check if the sale has a linked payment (if the payment_id exists)
        #######commented on 25 nov 2025 as they dont want auto payment
        # if self.sale_id.payment_id:
        #     print("Sale order already has an associated payment, skipping new payment creation.")
        #     self.state = 'invoiced'
        #
        #     return
        #######commented on 25 nov 2025 as they dont want auto payment




        # if existing_payments:
        #     # If there's already a posted payment for the invoice, skip creating a new payment
        #     print("Existing payment found for invoice, skipping payment creation.")

        #######commented on 25 nov 2025 as they dont want auto payment
        # else:
        #     # Register payment if no existing payment
        #     payment_wizard = self.env['account.payment.register'].with_context(
        #         active_model='account.move',
        #         active_ids=invoice.ids
        #     ).create({})
        #     payment_wizard.action_create_payments()
        #######commented on 25 nov 2025 as they dont want auto payment

        # Activate dependents
        dependent_members = self.product_line_ids_dep.mapped('dependent_id')
        print(dependent_members, 'pppppppppppppppp')
        today = datetime.today()

        exp_date = datetime(today.year + 1, 3, 31).date()

        dependent_members.write({'active': True, 'status': 'active', 'membership_validity': exp_date})

        # Update state
        self.state = 'invoiced'

    def action_view_invoices(self):
        self.ensure_one()

        if not self.sale_id:
            raise UserError("No sale order linked!")

        invoices = self.sale_id.invoice_ids

        action = self.env.ref('account.action_move_out_invoice_type').read()[0]
        action['domain'] = [('id', 'in', invoices.ids)]

        if len(invoices) == 1:
            action['views'] = [(self.env.ref('account.view_move_form').id, 'form')]
            action['res_id'] = invoices.id

        return action

class DependentProductsLine(models.Model):
    _name = 'dependent.products.line'
    _description = 'Dependent Product Line'

    dependent_renewal_id = fields.Many2one('dependent.renewal', string="Renewal Ref", ondelete='cascade')
    dependent_id = fields.Many2one('res.partner', string="Dependent Member")
    product_id = fields.Many2one('product.template', string="Membership Product")
    quantity = fields.Integer(string="Quantity", default=1)
    price_unit = fields.Float(string="Unit Price", compute='_compute_price', store=True)
    sub_total = fields.Float(string="Sub Total", compute='_compute_subtotal', store=True)
    dependent_type = fields.Selection(
        related='dependent_id.dependent_type',
        string='Dependent Type',
        store=True,  # Optional: only if you want it stored in DB
        readonly=True  # Optional: usually related fields are readonly
    )
    available_product_ids = fields.Many2many('product.template', compute='_compute_available_products',
                                             string="Available Products")

    @api.depends('product_id')
    def _compute_price(self):
        for line in self:
            line.price_unit = line.product_id.list_price if line.product_id else 0.0

    @api.depends('dependent_renewal_id.partner_id')
    def _compute_available_products(self):

        for line in self:
            products = self.env['product.template'].search([])
            renewal = line.dependent_renewal_id

            if renewal and renewal.partner_id:
                partner = renewal.partner_id
                age_year = 0
                if partner.dob:
                    d1 = datetime.strptime(str(partner.dob), '%Y-%m-%d')
                    d2 = datetime.today()
                    delta = relativedelta(d2, d1)
                    age_year = delta.years

                membership_type = partner.membership_type_id
                if not membership_type:
                    line.available_product_ids = self.env['product.template']
                    continue

                filtered = products.filtered(lambda p: (
                        p.membership and
                        p.age_from <= age_year and
                        p.age_to >= age_year and
                        membership_type in p.membership_type_ids
                ))

                line.available_product_ids = filtered
            else:
                line.available_product_ids = self.env['product.template']

    @api.depends('quantity', 'price_unit')
    def _compute_subtotal(self):
        for line in self:
            line.sub_total = line.quantity * line.price_unit


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        if self.member_ids:
            res['member_ids'] = [(6, 0, self.member_ids.ids)]
        return res