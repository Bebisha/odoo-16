from odoo import api, fields, models, _


class PaymentGateway(models.Model):
    _name = 'payment.gateway'
    _description = 'Payment Gateway'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'payment_method'

    name = fields.Char('Name')
    payment_method_id = fields.Many2one('payment.gateway.method', string="Payment Method ID", compute="compute_payment_method_id")
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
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
    blended_fee = fields.Float('Blended Fee')
    charge_back_fee = fields.Float('Charge Back Fee')
    gateway_charge = fields.Float('Gateway Charge', compute="_compute_charges")
    vat_gateway_charge = fields.Float('Vat Amount on Gateway Charge', compute="_compute_charges")
    receivable_amount = fields.Float('Receivable Amount', compute="_compute_charges")
    advance_checkout_ac_id = fields.Many2one('account.account', "Advance Checkout Account")
    group_gift_order_id = fields.Many2one('group.gift.orders', string="Order ID")
    order_create_date = fields.Datetime(string="Order Date")
    tax_account_id = fields.Many2one('account.account', "Vat Account")
    partner_id = fields.Many2one('res.partner', string="Settlement Party", related="payment_method_id.partner_id")
    ygg_table_id = fields.Integer("YGG Table Id")
    tax_id = fields.Many2one('account.tax', "Tax")
    company_id = fields.Many2one('res.company', string='Company')
    check_company = fields.Boolean(compute="compute_company")


    # TABLE VALUES
    payment_reference = fields.Char("Payment Reference")
    order_reference = fields.Char("Order Reference")
    invoice_id = fields.Integer('Invoice Id')
    amount = fields.Monetary('Amount')
    currency = fields.Char("Currency Symbol")
    currency_id = fields.Many2one('res.currency', string="Gateway Currency", compute="compute_currency")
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
    inter_tax_account_id = fields.Many2one('account.account', "Tax Account", company_dependent=True)
    deferred_receivable_id = fields.Many2one('account.account', "Deferred Receivable", company_dependent=True)
    sale_journal = fields.Many2one('account.account', 'Group Gift Sale Account', company_dependent=True)
    intercompany_checkout_ac_id = fields.Many2one('account.account', "Checkout Account", company_dependent=True)
    revenue_processing_fee_account_id = fields.Many2one('account.account', "Revenue Processing Fee Account", company_dependent=True)
    deferred_journal_id = fields.Many2one('account.journal', "Deferred Journal", company_dependent=True)
    sales_journal_id = fields.Many2one('account.journal', "Sales Journal", company_dependent=True)
    inter_company_journal_id = fields.Many2one('account.journal', "Inter company Journal", company_dependent=True)
    inter_company_account_id = fields.Many2one('account.account', 'Inter Company Account', company_dependent=True)

    #Group Gift
    group_gift_journal_id = fields.Many2one('account.journal', "Journal",
                                            help="This is using while registering group gift order payment", company_dependent=True)
    checkout_account_id = fields.Many2one('account.account', "Checkout Account", company_dependent=True)
    group_gift_gateway_fee_ac_id = fields.Many2one('account.account', "Group Gift Gateway Fee A/c", company_dependent=True)
    gf_payment_vat_input_ac = fields.Many2one('account.account', "Vat Input", company_dependent=True)
    receivable_journal_id = fields.Many2one('account.journal', "Receivable Journal", company_dependent=True)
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

    @api.depends('payment_method')
    @api.onchange('payment_method')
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

    @api.depends('currency_id')
    def compute_company(self):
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
        result = super(PaymentGateway, self).create(values)
        return result


class PaymentGatewayMethod(models.Model):
    _name = 'payment.gateway.method'
    _description = 'Payment Gateway Method'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name')
    db_name = fields.Char('Database Name')
    ygg_record_id = fields.Integer("YGG Record ID", copy=False)
    partner_id = fields.Many2one('res.partner', string="Amount Settlement Party",
                                 domain="[('is_gateway', '=', True)]")
    points_partner_id = fields.Many2one('res.partner', string="Point Settlement Party",
                                 domain="[('is_gateway', '=', True)]")
    company_id = fields.Many2one('res.company', 'Company')
    check_company = fields.Boolean('Check Company', compute="compute_company")
    currency_id = fields.Many2one('res.currency', 'Gateway Currency', help="Currency",
                                 default=lambda self: self.env.user.company_id.currency_id)
    points_only_supported = fields.Boolean("Points Only Supported")

    @api.depends('currency_id')
    @api.onchange('currency_id')
    def compute_company(self):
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
        if values.get('currency_id'):
            cur = self.env['res.currency'].browse(int(values['currency_id']))
            if cur.name == 'SAR':
                company = self.env['res.company'].search([('is_ksa', '=', True)], limit=1)
            else:
                company = self.env['res.company'].search([('is_uae', '=', True)], limit=1)
            values['company_id'] = company.id
        result = super(PaymentGatewayMethod, self).create(values)
        return result

