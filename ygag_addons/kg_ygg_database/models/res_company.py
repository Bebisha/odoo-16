# -*- coding: utf-8 -*-

from odoo import fields, models

ACCOUNT_DOMAIN = "['&', '&', '&', ('deprecated', '=', False), ('account_type', 'not in', ('asset_receivable','liability_payable','asset_cash','liability_credit_card')), ('company_id', '=', current_company_id), ('is_off_balance', '=', False)]"


class ResCompany(models.Model):
    _inherit = 'res.company'

    unique_id = fields.Char('Unique ID')
    is_ksa = fields.Boolean('YouGotaGift KSA')
    is_uae = fields.Boolean('YouGotaGift UAE')
    is_egp = fields.Boolean('YouGotaGift Egypt')
    is_kwd = fields.Boolean('YouGotaGift Kuwait')
    is_qar = fields.Boolean('YouGotaGift Qatar')
    is_inr = fields.Boolean('YouGotaGift India')
    arabic_name = fields.Char('Arabic Company Name')
    arabic_street = fields.Char('Arabic Street')
    arabic_street2 = fields.Char('Arabic Street 2')
    arabic_city = fields.Char('Arabic City')
    arabic_state = fields.Char('Arabic State')
    arabic_country = fields.Char('Arabic Country')

    intecom_journal_id = fields.Many2one('account.journal', string='Inter-Company Journal', company_dependent=True)
    intercompany_user_id = fields.Many2one('res.users', string='Inter-Company User', company_dependent=True)

    property_account_payable_id = fields.Many2one('account.account', company_dependent=True,
                                                  string="Account Payable",
                                                  domain="[('account_type', '=', 'liability_payable'), ('deprecated', '=', False), ('company_id', '=', current_company_id)]",
                                                  help="This account will be used instead of the default one as the payable account for the current partner",)
    property_account_receivables_id = fields.Many2one('account.account', company_dependent=True,
                                                      string="Account Receivable",
                                                      domain="[('account_type', '=', 'asset_receivable'), ('deprecated', '=', False), ('company_id', '=', current_company_id)]",
                                                      help="This account will be used instead of the default one as the receivable account for the current partner",)
    reward_sales_journal_id = fields.Many2one('account.journal', string='Sales Journal', company_dependent=True)

    # LEGACY

    legacy_sales_journal_id = fields.Many2one('account.journal', string='Sales Journal', company_dependent=True)
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal', domain="[('type', '=', 'bank')]")
    legacy_advance_account_id = fields.Many2one('account.account', string='Advance Account')
    payment_account_id = fields.Many2one('account.account', string='Payment Account')

    # GROUP GIFT

    payment_gateway_id = fields.Many2one('payment.gateway', string="Group Gift Payment Gateway", company_dependent=True)
    ecom_payment_gateway_id = fields.Many2one('ecom.payment.gateway', string="Ecom Payment Gateway", company_dependent=True)
    cost_sale_acc_id = fields.Many2one('account.account', string="Cost of Sale", company_dependent=True)

    #CONFIGURATION SETTINGS

    sale_payment_journal_id = fields.Many2one('account.journal', string='Sales Payment Journal', domain="[('type', '=', 'bank')]")
    topup_journal_id = fields.Many2one('account.journal', string='Topup Journal')
    comm_revenue_acc_id = fields.Many2one('account.account', string='Commission Revenue')
    comm_journal_id = fields.Many2one('account.journal', string='Commission Journal',
                                      help="Used as commission entry journal in commission calculation")
    redem_journal_id = fields.Many2one('account.journal', string='Redemption/Sold Entry Journal',
                                       help="Used as redemption entry journal in commission calculation")
    topup_account_id = fields.Many2one('account.account', string='Topup Account',
                                       help="Used as Topup account if topup account not in customer master")
    topup_product_id = fields.Many2one('product.product', string='Topup Product')
    advance_account_id = fields.Many2one('account.account', string='Advance Account')
    con_vendor_account_id = fields.Many2one('account.account', string='Control Vendor Account',
                                            help="Used for Inter-company commission entry", company_dependent=True)
    # GROUP GIFT ORDER CONFIGURATIONS

    revenue_processing_fee_account_id = fields.Many2one('account.account', "Revenue Processing Fee")
    deferred_receivable_id = fields.Many2one('account.account', "Deferred Receivable")
    sale_journal = fields.Many2one('account.account', 'Group Gift Sale Account')
    inter_company_account_id = fields.Many2one('account.account', 'Inter Company Account')

    receivable_journal_id = fields.Many2one('account.journal', "Receivable Journal")
    deferred_journal_id = fields.Many2one('account.journal', "Deferred Journal")
    sales_journal_id = fields.Many2one('account.journal', "Sales Journal")
    inter_company_journal_id = fields.Many2one('account.journal', "Inter Company Journal")
    advance_checkout_ac_id = fields.Many2one('account.account', "Advance Checkout Account")
    gf_payment_journal_id = fields.Many2one('account.journal', "Payment Journal", domain="[('type', '=', 'bank')]")

    # ECOM ORDER

    ecom_deferred_receivable_id = fields.Many2one('account.account', "Deferred Receivable")
    ecom_deferred_journal_id = fields.Many2one('account.journal', "Deferred Journal")
    ecom_sale_account_id = fields.Many2one('account.account', 'Sales Account')
    ecom_sales_journal_id = fields.Many2one('account.journal', "Sales Journal")
    ecom_revenue_processing_fee_account_id = fields.Many2one('account.account', "Revenue Processing Fee")
    normal_gift_sale_acc_id = fields.Many2one('account.account', "Normal Gift Sale")
    ecom_cost_sale_acc_id = fields.Many2one('account.account', string="Cost of Sale-Normal Sale")

    # WHITE LABEL ORDER

    white_deferred_receivable_id = fields.Many2one('account.account', "Deferred Receivable")
    white_deferred_journal_id = fields.Many2one('account.journal', "Deferred Journal")
    white_sales_journal_id = fields.Many2one('account.journal', "Sales Journal")
    white_revenue_processing_fee_account_id = fields.Many2one('account.account', "Handling Fee Account")
    white_label_sale_acc_id = fields.Many2one('account.account', "White Label Sale")
    white_cost_sale_acc_id = fields.Many2one('account.account', string="Cost of Sale-White Label")
    white_vat_input_acc_id = fields.Many2one('account.account', string="Vat Input")
    white_vat_output_acc_id = fields.Many2one('account.account', string="Vat Output")

    #COMMISSION
    discount_account_id = fields.Many2one('account.account',
                                          string='Discount Account')
    taxable_account_id = fields.Many2one('account.account',
                                         string='Taxable Account')
    nontaxable_account_id = fields.Many2one('account.account',
                                            string='Non-Taxable Account')

    unrealised_acc_id = fields.Many2one('account.account', string='Non-GenericUnrealised Commission')
    generic_unrealised_acc_id = fields.Many2one('account.account', string='Generic Unrealised Commission')
    commission_revenue_acc_id = fields.Many2one('account.account', string='Commission Revenue')
    receivable_clearing_acc_id = fields.Many2one('account.account', string='Receivable Clearing')

    #Inventory

    inventory_stock_acc_id = fields.Many2one('account.account', string='Inventory Stock')
    inventory_payable_acc_id = fields.Many2one('account.account', string='Inventory Account Payable')
    inventory_transit_acc_id = fields.Many2one('account.account', string='Inventory In-Transit')
    unrealised_comm_acc_id = fields.Many2one('account.account', string='Unrealised Commission')

    #GIFT SHOP
    gift_payment_journal_id = fields.Many2one('account.journal', "Payment Journal", domain="[('type', '=', 'bank')]")
    gift_invoice_journal_id = fields.Many2one('account.journal', "Invoice Journal", domain="[('type', '=', 'sale')]")

    _sql_constraints = [('unique_id_uniq', 'unique (unique_id)', "Unique ID already exists !")]
