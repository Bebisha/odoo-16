from odoo import api, fields, models, _


class EcomPaymentGateway(models.Model):
    _name = 'ecom.payment.gateway'
    _description = 'Ecom Payment Gateway'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'payment_method_id'

    name = fields.Char('Name')
    payment_method_id = fields.Many2one(
        "payment.gateway.method",
        string="Payment Method ID",
        compute="compute_payment_method_id",
        store=True,
    )
    ygg_record_id = fields.Integer('YGG Record ID', copy=False)
    payment_gateway_fees = fields.Float('Payment Gateway Fee')
    gateway_fee = fields.Float('Gateway Charge', compute="_compute_gateway_fee")
    authorisation_fee = fields.Float('Authorisation Fee')
    created_on = fields.Datetime("Date Added")
    modified_on = fields.Datetime("Modified On")
    amount_by_point = fields.Monetary('Amount By Point')
    amount_by_card = fields.Monetary('Amount By Card')
    capture_fee = fields.Float('Capture Fee')
    void_fee = fields.Float('Void Fee')
    refund_fee = fields.Float('Refund Fee')
    gateway_charge = fields.Float('Gateway Charge', compute="_compute_charges")
    vat_gateway_charge = fields.Float('Vat Amount on Gateway Charge', compute="_compute_charges")
    receivable_amount = fields.Float('Receivable Amount', compute="_compute_charges")
    blended_fee = fields.Float('Blended Fee')
    charge_back_fee = fields.Float('Charge Back Fee')
    advance_checkout_ac_id = fields.Many2one('account.account', "Advance Checkout Account")
    tax_account_id = fields.Many2one('account.account', "Vat Account")
    partner_id = fields.Many2one(
        "res.partner", string="Customer", compute="_compute_partner_id"
    )
    ygg_table_id = fields.Integer("YGG Table Id")
    tax_id = fields.Many2one('account.tax', "Tax")
    company_id = fields.Many2one('res.company', 'Company')

    # TABLE VALUES
    payment_reference = fields.Char("Payment Reference")
    order_reference = fields.Char("Order Reference")
    invoice_id = fields.Integer('Invoice Id')
    amount = fields.Monetary('Amount')
    currency = fields.Char("Currency Symbol")
    currency_id = fields.Many2one('res.currency', string="Settlement Currency", compute="compute_currency")
    revenue_processing_fee = fields.Monetary('Service Charge')
    vat_amount = fields.Monetary("Vat Amount on Service Charge")
    base_amount = fields.Float("Base Amount")
    payment_status = fields.Selection([('initiated', 'Initiated'),
                                       ('pending', 'Pending'),
                                       ('paid', 'Paid'),
                                       ('expired', 'Expired'),
                                       ('voided', 'Voided'),
                                       ('authorized', 'Authorized'),
                                       ('chargeback', 'Charge Back'),
                                       ('reversed', 'Reversed'),
                                       ('declined', 'Declined'),
                                       ('cancelled', 'Cancelled'),
                                       ('rejected', 'Rejected'),
                                       ('failed', 'Failed'),
                                       ('refunded', 'Refunded'),
                                       ('declined_retry', 'Declined Retry'),
                                       ('error', 'Error'),
                                       ('none', 'None'),
                                       ], string="Payment Status", copy=False, )
    transaction_id = fields.Char('Transaction ID')
    payment_scheme = fields.Char('Payment Scheme')
    payment_gateway = fields.Char('Payment Gateway')
    payment_method = fields.Char('Payment Method')
    is_gcc_card = fields.Boolean('Is GCC Card')
    customer_name = fields.Char('Customer Name')
    customer_email = fields.Char('Customer Email')
    name_on_card = fields.Char('Name on Card')
    paid_amount = fields.Monetary('Paid Amount')
    db_name = fields.Char('DB Name')
    entry_created = fields.Char('Entry Created', default=False)

    # INTERCOMPANY
    ecom_revenue_processing_fee_account_id = fields.Many2one('account.account', "Revenue Processing Fee Account", company_dependent=True)
    ecom_deferred_journal_id = fields.Many2one('account.journal', "Deferred Journal", company_dependent=True)
    ecom_deferred_receivable_id = fields.Many2one('account.account', "Deferred Receivable", company_dependent=True)
    ecom_sales_journal_id = fields.Many2one('account.journal', "Sales Journal", company_dependent=True)

    #ECOM
    normal_gift_sale_acc_id = fields.Many2one('account.account', "Normal Gift Sale A/c", company_dependent=True)
    white_label_sale_acc_id = fields.Many2one('account.account', "White Label Sale A/c", company_dependent=True)
    normal_gift_adv_acc_id = fields.Many2one('account.account', "Normal Gift Advance", company_dependent=True)
    white_label_adv_acc_id = fields.Many2one('account.account', "White Label Advance", company_dependent=True)
    journal_id = fields.Many2one('account.journal', string="Journal", help="This is using while registering Ecom order payment", company_dependent=True)
    ecom_checkout_account_id = fields.Many2one('account.account', "Ecom Checkout Account", company_dependent=True)
    gateway_fee_ac_id = fields.Many2one('account.account', "Gateway Fee Account", company_dependent=True)
    payment_vat_input_ac = fields.Many2one('account.account', "Vat Input", company_dependent=True)

    ecom_order_id = fields.Many2one('ecom.orders', string="Order ID")
    ecom_date_placed = fields.Datetime("Date Placed")

    check_company = fields.Boolean(compute="compute_check_company")
    settlement_id = fields.Char("Settlement ID")

    @api.depends('payment_reference')
    @api.onchange('payment_reference')
    def _compute_charges(self):
        for rec in self:
            rec.gateway_charge = 0
            rec.vat_gateway_charge = 0
            rec.receivable_amount = 0
            rec.settlement_id = False
            pg_import = self.env['pg.import'].search([('payment_reference', '=', rec.payment_reference)])
            if pg_import:
                rec.gateway_charge = sum(pg_import.mapped('gateway_charge'))
                rec.vat_gateway_charge = sum(pg_import.mapped('vat_amount'))
                rec.receivable_amount = sum(pg_import.mapped('receivable_amount'))
                rec.settlement_id = pg_import[0].settlement_id

    @api.onchange('currency_id')
    @api.depends('currency_id')
    def compute_check_company(self):
        for rec in self:
            if rec.currency_id.name == 'SAR':
                company = self.env['res.company'].search([('is_ksa', '=', True)], limit=1)
                rec.check_company = False
                rec.company_id = company.id
            else:
                rec.check_company = True
                company = self.env['res.company'].search([('is_uae', '=', True)], limit=1)
                rec.company_id = company.id

    @api.model
    def create(self, values):
        if values.get('currency'):
            if values.get('currency') == 'SAR':
                company = self.env['res.company'].search([('is_ksa', '=', True)], limit=1)
            else:
                company = self.env['res.company'].search([('is_uae', '=', True)], limit=1)
            values['company_id'] = company.id
        result = super(EcomPaymentGateway, self).create(values)
        return result

    @api.depends('payment_method', 'currency_id')
    @api.onchange('payment_method', 'currency_id')
    def compute_payment_method_id(self):
        for rec in self:
            if rec.payment_method:
                pay_method = self.env['payment.gateway.method'].sudo().search([('name', '=', rec.payment_method), ('currency_id', '=', rec.currency_id.id)], limit=1)
                if pay_method:
                    rec.payment_method_id = pay_method.id
                else:
                    pay_method = self.env['payment.gateway.method'].create({
                     'name': rec.payment_method,
                     'currency_id': rec.currency_id.id,
                     })
                    rec.payment_method_id = pay_method.id
            else:
                rec.payment_method_id = False

    @api.depends('authorisation_fee', 'capture_fee', 'void_fee', 'blended_fee', 'charge_back_fee', 'refund_fee')
    def _compute_gateway_fee(self):
        for rec in self:
            rec.gateway_fee = rec.authorisation_fee + rec.capture_fee + rec.void_fee + rec.blended_fee + rec.charge_back_fee + rec.refund_fee

    @api.depends('currency')
    def compute_currency(self):
        for rec in self:
            if rec.currency:
                cur_obj = self.env['res.currency'].search([('name', '=', rec.currency)], limit=1)
                rec.currency_id = cur_obj.id
            else:
                rec.currency_id = False

    @api.depends(
        "payment_method_id",
        "payment_method_id.points_only_supported",
        "payment_method_id.points_partner_id",
        "payment_method_id.partner_id"
    )
    def _compute_partner_id(self):
        for record in self:
            if record.payment_method_id.points_only_supported:
                record.partner_id = record.payment_method_id.points_partner_id.id
            else:
                record.partner_id = record.payment_method_id.partner_id.id
