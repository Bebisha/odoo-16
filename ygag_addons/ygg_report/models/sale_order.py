from datetime import date
from odoo import models, fields,api,_

READONLY_FIELD_STATES = {
    state: [('readonly', True)]
    for state in {'sale', 'done', 'cancel'}
}


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_multi_currency = fields.Boolean('Is Multi Currency', compute="compute_multi_currency_id")
    base_currency_id = fields.Many2one(related="partner_id.base_currency_id", string="Base Currency")
    po_number = fields.Char("PO Number")
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string="Customer",
        required=True, readonly=False, change_default=True, index=True,
        tracking=1,
        states=READONLY_FIELD_STATES,
        domain="[('type', '!=', 'private'), ('company_id', 'in', (False, company_id)), ('customer_rank','>', 0)]")
    amount_untaxed_in_base_currency = fields.Monetary('Untaxed Amount in Base Currency', compute='_compute_amount_base_currency', currency_field='base_currency_id')
    amount_tax_in_base_currency = fields.Monetary('Taxed Amount in Base Currency', compute='_compute_amount_base_currency', currency_field='base_currency_id')
    amount_total_in_base_currency = fields.Monetary('Total Amount in Base Currency', compute='_compute_amount_base_currency', currency_field='base_currency_id')

    def _compute_amount_base_currency(self):
        for rec in self:
            untaxed_amount = rec.base_currency_id._convert(
                        rec.amount_untaxed, rec.currency_id, self.env.company, rec.date_order or date.today())
            tax_amount = rec.base_currency_id._convert(
                        rec.amount_tax, rec.currency_id, self.env.company, rec.date_order or date.today())
            total_amount = rec.base_currency_id._convert(
                        rec.amount_total, rec.currency_id, self.env.company, rec.date_order or date.today())

            rec.amount_untaxed_in_base_currency = untaxed_amount
            rec.amount_tax_in_base_currency = tax_amount
            rec.amount_total_in_base_currency = total_amount

    @api.depends('order_line')
    @api.onchange('order_line')
    def compute_multi_currency_id(self):
        for i in self:
            if i.order_line:
                i.is_multi_currency = True if True in i.order_line.mapped('is_multi_currency') else False
            else:
                i.is_multi_currency = False


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    exchange_rate = fields.Float('Forex Rate')
    converted_currency_id = fields.Many2one('res.currency', string="Currency", readonly=True)
    customer_id = fields.Many2one(related="order_id.partner_id", string="Partner")
    partner_base_currency_id = fields.Many2one(related="customer_id.base_currency_id", string="Partner Base Currency")
    converted_amount = fields.Float('Unit Price(Local Currency)')
    amount_in_base_currency = fields.Float('Amount in Base Currency', compute='_compute_amount_in_base_currency')
    unit_price_in_partner_base_currency = fields.Float('Unit Price in Partner Base Currency', compute='_compute_amount_in_base_currency', currency_field='partner_base_currency_id')
    subtotal_in_partner_base_currency = fields.Float('Subtotal in Partner Base Currency', compute='_compute_amount_in_base_currency', currency_field='partner_base_currency_id')
    is_multi_currency = fields.Boolean(compute='check_multi_currency')

    @api.onchange('product_id')
    def onchange_brand_id(self):
        for rec in self:
            if rec.product_id.retailer_id.base_currency_id:
                rec.converted_currency_id = rec.product_id.retailer_id.base_currency_id.id
            else:
                rec.converted_currency_id = rec.currency_id.id

    @api.depends('product_id', 'converted_currency_id', 'product_uom_qty')
    def check_multi_currency(self):
        for i in self:
            if i.currency_id:
                base_currency = i.currency_id.id
                if base_currency != i.converted_currency_id.id:
                    i.is_multi_currency = True
                else:
                    i.is_multi_currency = False
            else:
                i.is_multi_currency = False

    @api.onchange('converted_currency_id', 'amount_in_base_currency', 'product_uom_qty')
    def onchange_amount_in_base_currency(self):
        self.price_unit = self.amount_in_base_currency

    @api.onchange('converted_currency_id')
    def onchange_converted_currency_id(self):
        for record in self:
            currency_rates = record.converted_currency_id._get_rates(record.company_id,
                                                                         record.order_id.date_order or fields.Date.context_today(
                                                                             record))

            record.exchange_rate = currency_rates.get(record.converted_currency_id.id)

    @api.onchange('converted_currency_id', 'converted_amount', 'exchange_rate')
    def _compute_amount_in_base_currency(self):
        for record in self:
            if record.converted_currency_id.id != record.order_id.currency_id.id:
                converted_amount = record.converted_currency_id._convert(
                        record.converted_amount, record.order_id.currency_id, self.env.company, record.order_id.date_order or date.today())

                record.amount_in_base_currency = converted_amount
            else:
                record.amount_in_base_currency = record.converted_amount

            subtotal_amount = record.converted_currency_id._convert(
                record.price_subtotal, record.order_id.base_currency_id, self.env.company, record.order_id.date_order or date.today())
            record.subtotal_in_partner_base_currency = subtotal_amount
            price_unit_amount = record.converted_currency_id._convert(
                record.price_unit, record.order_id.base_currency_id, self.env.company, record.order_id.date_order or date.today())
            record.unit_price_in_partner_base_currency = price_unit_amount