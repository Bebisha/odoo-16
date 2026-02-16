from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class YggProformaInvoice(models.Model):
    _name = 'ygg.proforma.invoice'
    _rec_name = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Proforma Invoice'
    _order = 'id desc'

    name = fields.Char('name', default='New', copy=False, readonly=True)
    partner_id = fields.Many2one('res.partner', string="Corporate", domain="[('customer_rank', '>', 0), ('customer_type', '=', 'pre_paid')]", copy=False, required=True)
    state = fields.Selection([('draft', 'Draft'),
                                     ('done', 'Done')], string="Status", required=True, default='draft')
    currency_id = fields.Many2one('res.currency', string="Currency", related="partner_id.base_currency_id")
    reference = fields.Char(string="Reference", required=True, copy=False)
    selected = fields.Boolean(string="Selected", copy=False, compute="compute_selected")
    date = fields.Date(string="Date", required=True, copy=False)
    proforma_line_ids = fields.One2many('ygg.proforma.line', 'proforma_id', string="Proforma Invoice Lines", copy=False)
    amount_total = fields.Monetary(string="Untaxed Amount", compute="compute_total")
    customer_name = fields.Char(string="Customer Name", required=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    service_charge_total = fields.Monetary(string="Total Service Charge", compute="compute_total")
    amount_tax = fields.Monetary(string="Total Vat", compute="compute_total")
    subtotal_amount = fields.Monetary(string="Total", compute="compute_total")
    po_number = fields.Char(string="PO Number")
    payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string="Payment Terms",
        store=True, readonly=False, check_company=True,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    is_multi_currency = fields.Boolean('Is Multi Currency', compute="compute_multi_currency_id")

    @api.depends('proforma_line_ids')
    @api.onchange('proforma_line_ids')
    def compute_multi_currency_id(self):
        for i in self:
            if i.proforma_line_ids:
                i.is_multi_currency = True if True in i.proforma_line_ids.mapped('is_multi_currency') else False
            else:
                i.is_multi_currency = False

    def compute_selected(self):
        for rec in self:
            topup = self.env['ygg.topup'].search([('proforma_id', '=', rec.id)])
            if topup:
                rec.selected = True
            else:
                rec.selected = True

    @api.onchange('partner_id')
    def onchange_partner(self):
        self.customer_name = self.partner_id.name

    @api.onchange("company_id")
    def _onchange_company_id(self):
        for line in self.proforma_line_ids:
            if line.company_id != line.tax_id.company_id:
                line.tax_id = None

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code(
                'ygg.proforma.invoice') or False
        res = super(YggProformaInvoice, self).create(vals)
        return res

    @api.depends('proforma_line_ids.qty', 'proforma_line_ids.price_unit', 'proforma_line_ids.service_charge')
    def compute_total(self):
        for rec in self:
            rec.amount_total = sum(rec.proforma_line_ids.mapped('sub_total'))
            rec.service_charge_total = sum(rec.proforma_line_ids.mapped('service_charge'))
            total_tax = 0
            for line in rec.proforma_line_ids:
                total_tax += line.service_charge * (line.tax_id.amount/100)
            rec.amount_tax = total_tax
            rec.subtotal_amount = sum(rec.proforma_line_ids.mapped('sub_total')) + sum(rec.proforma_line_ids.mapped('service_charge')) + total_tax

    def action_done(self):
        for rec in self.proforma_line_ids:
            if rec.sub_total <= 0:
                raise UserError('The Sub Total must be greater than zero.')
            if not rec.converted_currency_id:
                raise UserError(
                    _(
                        "Product currency is missing. Please specify a valid currency in product"
                    )
                )
        self.write({'state': 'done'})

    def action_reset(self):
        self.write({'state': 'draft'})


class YggProformaLine(models.Model):
    _name = 'ygg.proforma.line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'YGG Proforma Line'
    _order = 'id desc'

    proforma_id = fields.Many2one('ygg.proforma.invoice', string="Proforma Invoice")
    sequence = fields.Integer("Sequence")
    currency_id = fields.Many2one(related="proforma_id.currency_id", string="Currency")
    product_id = fields.Many2one('product.product', string="Product")
    name = fields.Char(string="Description", required=True)
    qty = fields.Float(string="Quantity")
    price_unit = fields.Float(string="Price Unit(Inv Currency)", readonly=False)
    service_charge_per = fields.Float(string="Service Charge %", default=0)
    service_charge = fields.Monetary(string="Service Charge(Inv Currency)")
    tax_id = fields.Many2one("account.tax")
    converted_currency_id = fields.Many2one('res.currency', string="Currency", help="Base currency of brand retailer", related="product_id.ygg_currency_id")
    converted_amount = fields.Float('Unit Price(Local Currency)')
    amount_in_base_currency = fields.Float('Amount in Base Currency', compute='_compute_amount_in_base_currency')
    sub_total = fields.Monetary(string="Subtotal(Inv Currency)", compute="compute_sub_total")
    exchange_rate = fields.Float('Forex Rate')
    is_multi_currency = fields.Boolean(compute='check_multi_currency')
    company_id = fields.Many2one(
        "res.company", "Company", related='proforma_id.company_id'
    )

    @api.depends('product_id', 'converted_currency_id', 'qty')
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

    @api.onchange('exchange_rate', 'converted_amount')
    def total_price_unit(self):
        for record in self:
            if record.converted_currency_id != record.currency_id:
                record.price_unit = record.converted_amount * record.exchange_rate
            else:
                record.converted_amount = 0

    @api.onchange("converted_currency_id")
    def onchange_converted_currency_id(self):
        for record in self:
            record.exchange_rate = 0
            exchange_rate_rec = self.env["ygg.exchange.rate"].search(
                [
                    ("from_cur_id", "=", record.proforma_id.currency_id.id),
                    ("to_cur_id", "=", record.converted_currency_id.id),
                ],
                limit=1,
            )
            if exchange_rate_rec:
                record.exchange_rate = exchange_rate_rec.sell_rate

    @api.onchange('converted_currency_id', 'converted_amount', 'exchange_rate')
    def _compute_amount_in_base_currency(self):
        for record in self:
            if record.converted_currency_id.id != record.proforma_id.currency_id.id:
                converted_amount = record.converted_currency_id._convert(
                        record.converted_amount, record.proforma_id.currency_id, self.env.company, record.proforma_id.date or date.today())
                record.amount_in_base_currency = converted_amount
            else:
                record.amount_in_base_currency = record.converted_amount

    @api.depends('service_charge_per', 'price_unit', 'converted_amount', 'qty')
    @api.onchange('service_charge_per', 'price_unit', 'converted_amount', 'qty')
    def compute_service_charge(self):
        for rec in self:
            rec.service_charge = (rec.qty * rec.price_unit) * rec.service_charge_per

    @api.onchange('qty', 'price_unit')
    def compute_sub_total(self):
        for rec in self:
            rec.sub_total = rec.qty * rec.price_unit

    @api.onchange('product_id')
    def compute_product_id(self):
        for rec in self:
            rec.name = rec.product_id.name
