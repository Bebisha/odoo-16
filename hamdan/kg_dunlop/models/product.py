# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.addons.web_approval.models.approval_mixin import _APPROVAL_STATES
from odoo.exceptions import ValidationError
from lxml import etree


class Product(models.Model):
    _name = 'product.product'
    _inherit = ['approval.mixin', 'product.product']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    approved = fields.Boolean(string="Approved", default=False)

    def update_internal_reference(self):
        for rec in self:
            company_id = self.env.company.id
            company = self.env['res.company'].browse(company_id)
            if company.company_code and not rec.default_code:
                if company.real_estate:
                    sequence_code = 'vendor.reff.seq.real'
                elif company.dunlop:
                    sequence_code = 'vendor.reff.seq.dunlop'
                elif company.transport:
                    sequence_code = 'vendor.reff.seq.transport'
                elif company.travel_tourism:
                    sequence_code = 'vendor.reff.seq.travel_tourism'
                elif company.head_quarters:
                    sequence_code = 'vendor.reff.seq.head_quarters'
                else:
                    sequence_code = 'vendor.reff.seq.pers'
                sequence_date = fields.Date.today()
                seq = str(company.company_code) + self.env['ir.sequence'].next_by_code(sequence_code,
                                                                                       sequence_date=sequence_date)
                rec.default_code = seq
                rec.vendor_seq = rec.product_tmpl_id.default_code

            # values['default_code'] = seq

    @api.model
    def create(self, values):
        if not self.env.user.has_group('kg_dunlop.product_creation_group'):
            raise ValidationError(_('You are not allowed to create a product. Please contact the administrator.'))
        result = super(Product, self).create(values)
        result.update_internal_reference()
        return result


    def name_get(self):
        res = super(Product, self).name_get()

        result = []
        for rec in self:
            variant_names = ' '.join(rec.product_template_variant_value_ids.mapped('name'))
            if not self.env.company.dunlop:
                name = rec.name if rec.name else ''
                code = rec._context.get('display_default_code',
                                        True) and rec.default_code if rec.default_code else False or False
                if code:
                    name = '[%s] %s %s' % (code, name, variant_names)
                    result.append((rec.id, name))
                else:
                    name = '%s %s' % (name, variant_names)
                    result.append((rec.id, name))
            else:
                if rec.vendor_seq:
                    name = rec.name if rec.name else ''
                    code = rec.vendor_seq if rec.vendor_seq else False or False
                    if code:
                        name = '[%s] - %s %s' % (code, name, variant_names)
                        result.append((rec.id, name))
                else:
                    name = rec.name if rec.name else ''
                    code = rec._context.get('display_default_code',
                                            True) and rec.default_code if rec.default_code else False or False
                    if code:
                        name = '[%s] %s %s' % (code, name, variant_names)
                        result.append((rec.id, name))
                    else:
                        name = '%s %s' % (name, variant_names)
                        result.append((rec.id, name))
        if result:
            return result
        return res



    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = list(args or [])
        if name:
            args += ['|', '|', ('name', operator, name), ('default_code', operator, name),
                     ('vendor_seq', operator, name)]
        return self._search(args, limit=limit, access_rights_uid=name_get_uid)


class ProductTemplate(models.Model):
    _name = 'product.template'
    _inherit = ['approval.mixin', 'product.template']

    # APPROVAL
    approval_state = fields.Selection(string='Approval Status', selection=_APPROVAL_STATES, required=False, copy=False,
                                      is_approval_state=True, tracking=True)
    # project_template_use_documents = fields.Char()
    charges = fields.Selection(selection=[
        ('beah_charges', 'Beah Charges'),
        ('customs_duty_purchase', 'Customs Duty-Purchase'),
        ('do_terminal', 'DO & Terminal'),
        ('inspection_charges', 'Inspection Charges'),
        ('sea_freight_purchase', 'Sea Freight Purchase'),
        ('transport_charges', 'Transport Charges'),
    ], string="Default Charges")

    vendor_seq = fields.Char(string='Vendor Product Reference')
    # overriding existing field to add Tracking
    invoice_policy = fields.Selection(
        [('order', 'Ordered quantities'),
         ('delivery', 'Delivered quantities')], string='Invoicing Policy',
        compute='_compute_invoice_policy', store=True, readonly=False, precompute=True,
        help='Ordered Quantity: Invoice quantities ordered by the customer.\n'
             'Delivered Quantity: Invoice quantities delivered to the customer.', tracking=True)
    # list_price: catalog price, user defined
    list_price = fields.Float(
        'Sales Price', default=1.0,
        digits='Product Price',
        help="Price at which the product is sold to customers.", tracking=True)
    standard_price = fields.Float(
        'Cost', compute='_compute_standard_price',
        inverse='_set_standard_price', search='_search_standard_price',
        digits='Product Price', groups="base.group_user",
        help="""In Standard Price & AVCO: value of the product (automatically computed in AVCO).
        In FIFO: value of the next unit that will leave the stock (automatically computed).
        Used to value the product when the purchase cost is not known (e.g. inventory adjustment).
        Used to compute margins on sale orders.""", tracking=True)
    barcode = fields.Char('Barcode', compute='_compute_barcode', inverse='_set_barcode', search='_search_barcode',
                          tracking=True)
    available_in_pos = fields.Boolean(string='Available in POS',
                                      help='Check if you want this product to appear in the Point of Sale.',
                                      default=False, tracking=True)
    purchase_method = fields.Selection([
        ('purchase', 'On ordered quantities'),
        ('receive', 'On received quantities'),
    ], string="Control Policy", help="On ordered quantities: Control bills based on ordered quantities.\n"
                                     "On received quantities: Control bills based on received quantities.",
        default="receive", tracking=True)
    company_id = fields.Many2one(
        'res.company', 'Company', index=True, tracking=True)

    @api.depends('product_variant_ids', 'product_variant_ids.default_code')
    def _compute_default_code(self):
        unique_variants = self.filtered(lambda template: len(template.product_variant_ids) == 1)
        for template in unique_variants:
            template.default_code = template.product_variant_ids.default_code

    def approve(self):
        result = super(ProductTemplate, self).approve()
        self.write({'active': True})
        return result


class ProductSupplierInfo(models.Model):
    _inherit = 'product.supplierinfo'

    purchase_id = fields.Many2one('purchase.order', string="Purchase Order", readonly=True)
    date = fields.Datetime(string="Date", related='purchase_id.date_approve')
    # tax_ids = fields.Many2many('account.tax', string="tax")
    amount_tax = fields.Float(string="Tax amount", digits='Product Unit of Measure', readonly=True)


class ProductAttrbiutes(models.Model):
    _inherit = "product.attribute"

    is_year = fields.Boolean('Is Year')
