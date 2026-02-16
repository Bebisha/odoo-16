from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    sale_payment_journal_id = fields.Many2one('account.journal', related="company_id.sale_payment_journal_id", readonly=False, string='Sales Payment Journal', domain="[('type', '=', 'bank')]")
    reward_sales_journal_id = fields.Many2one('account.journal', related="company_id.reward_sales_journal_id", readonly=False, string='Sales Journal')
    topup_journal_id = fields.Many2one('account.journal', related="company_id.topup_journal_id", readonly=False, string='Topup Journal')
    comm_revenue_acc_id = fields.Many2one('account.account', related="company_id.comm_revenue_acc_id", readonly=False, string='Commission Revenue Account')
    comm_journal_id = fields.Many2one('account.journal', related="company_id.comm_journal_id", readonly=False, string='Commission Journal',
                                      help="Used as commission entry journal in commission calculation")
    redem_journal_id = fields.Many2one('account.journal', related="company_id.redem_journal_id", readonly=False, string='Redemption/Sold Entry Journal',
                                       help="Used as redemption entry journal in commission calculation")
    # intecom_journal_id = fields.Many2one('account.journal', string='Inter-Company Journal')
    topup_account_id = fields.Many2one('account.account', related="company_id.topup_account_id", readonly=False, string='Topup Account',
                                       help="Used as Topup account if topup account not in customer master")
    topup_product_id = fields.Many2one('product.product', related="company_id.topup_product_id", readonly=False, string='Topup Product')
    advance_account_id = fields.Many2one('account.account', related="company_id.advance_account_id", readonly=False, string='Advance Account')
    con_vendor_account_id = fields.Many2one('account.account', related="company_id.con_vendor_account_id", readonly=False, string='Control Vendor Account',
                                            help="Used for Inter-company commission entry")

    # LEGACY CONFIGURATIONS

    legacy_sales_journal_id = fields.Many2one('account.journal', related="company_id.legacy_sales_journal_id", readonly=False, string='Sales Journal')
    payment_journal_id = fields.Many2one('account.journal', related="company_id.payment_journal_id", readonly=False, string='Payment Journal', domain="[('type', '=', 'bank')]")
    legacy_advance_account_id = fields.Many2one('account.account', related="company_id.legacy_advance_account_id", readonly=False, string='Advance Account')
    payment_account_id = fields.Many2one('account.account', related="company_id.payment_account_id", readonly=False, string='Payment Account')

    # GROUP GIFT ORDER CONFIGURATIONS

    revenue_processing_fee_account_id = fields.Many2one('account.account', related="company_id.revenue_processing_fee_account_id", readonly=False, string="Revenue Processing Fee")
    deferred_receivable_id = fields.Many2one('account.account', related="company_id.deferred_receivable_id", readonly=False, string="Deferred Receivable")
    sale_journal = fields.Many2one('account.account', related="company_id.sale_journal", readonly=False, string='Group Gift Sale Account')
    inter_company_account_id = fields.Many2one('account.account', related="company_id.inter_company_account_id", readonly=False, string='Inter Company Account')

    receivable_journal_id = fields.Many2one('account.journal', related="company_id.receivable_journal_id", readonly=False, string="Receivable Journal")
    deferred_journal_id = fields.Many2one('account.journal', related="company_id.deferred_journal_id", readonly=False, string="Deferred Journal")
    sales_journal_id = fields.Many2one('account.journal', related="company_id.sales_journal_id", readonly=False, string="Sales Journal")
    inter_company_journal_id = fields.Many2one('account.journal', related="company_id.inter_company_journal_id", readonly=False, string="Inter Company Journal")
    cost_sale_acc_id = fields.Many2one('account.account', related="company_id.cost_sale_acc_id", readonly=False, string="Cost of Sale")
    advance_checkout_ac_id = fields.Many2one('account.account', related="company_id.advance_checkout_ac_id", readonly=False, string="Advance Checkout Account")
    gf_payment_journal_id = fields.Many2one('account.journal', related="company_id.gf_payment_journal_id", readonly=False, string="Payment Journal", domain="[('type', '=', 'bank')]")


    #ECOM ORDER

    ecom_deferred_receivable_id = fields.Many2one('account.account', related="company_id.ecom_deferred_receivable_id", readonly=False, string="Deferred Receivable")
    ecom_deferred_journal_id = fields.Many2one('account.journal', related="company_id.ecom_deferred_journal_id", readonly=False, string="Deferred Journal")
    ecom_sale_account_id = fields.Many2one('account.account', related="company_id.ecom_sale_account_id", readonly=False, string='Sales Account')
    ecom_sales_journal_id = fields.Many2one('account.journal', related="company_id.ecom_sales_journal_id", readonly=False, string="Sales Journal")
    ecom_revenue_processing_fee_account_id = fields.Many2one('account.account', related="company_id.ecom_revenue_processing_fee_account_id", readonly=False, string="Revenue Processing Fee")
    normal_gift_sale_acc_id = fields.Many2one('account.account', related="company_id.normal_gift_sale_acc_id", readonly=False, string="Normal Gift Sale")
    ecom_cost_sale_acc_id = fields.Many2one('account.account', related="company_id.ecom_cost_sale_acc_id", readonly=False, string="Cost of Sale-Normal")

    # WHITE LABEL ORDER

    white_deferred_receivable_id = fields.Many2one('account.account', related="company_id.white_deferred_receivable_id",
                                                  readonly=False, string="Deferred Receivable")
    white_deferred_journal_id = fields.Many2one('account.journal', related="company_id.white_deferred_journal_id",
                                               readonly=False, string="Deferred Journal")
    white_sales_journal_id = fields.Many2one('account.journal', related="company_id.white_sales_journal_id",
                                            readonly=False, string="Sales Journal")
    white_revenue_processing_fee_account_id = fields.Many2one('account.account',
                                                             related="company_id.white_revenue_processing_fee_account_id",
                                                             readonly=False, string="Handling Fee")

    white_label_sale_acc_id = fields.Many2one('account.account', related="company_id.white_label_sale_acc_id",
                                              readonly=False, string="White Label Sale")
    white_cost_sale_acc_id = fields.Many2one('account.account', related="company_id.white_cost_sale_acc_id",
                                                  readonly=False, string="Cost of Sale-White Label")
    white_vat_input_acc_id = fields.Many2one('account.account', related="company_id.white_vat_input_acc_id",
                                             readonly=False, string="Vat Input")
    white_vat_output_acc_id = fields.Many2one('account.account', related="company_id.white_vat_output_acc_id",
                                              readonly=False, string="Vat Output")

    #Commission

    discount_account_id = fields.Many2one('account.account', related="company_id.discount_account_id", readonly=False, string='Discount Account')
    taxable_account_id = fields.Many2one('account.account', related="company_id.taxable_account_id", readonly=False, string='Taxable Account')
    nontaxable_account_id = fields.Many2one('account.account', related="company_id.nontaxable_account_id", readonly=False, string='Non-Taxable Account')
    unrealised_acc_id = fields.Many2one('account.account', related="company_id.unrealised_acc_id", readonly=False, string='Non-Generic Unrealised Commission')
    generic_unrealised_acc_id = fields.Many2one('account.account', related="company_id.generic_unrealised_acc_id", readonly=False, string='Generic Unrealised Commission')
    commission_revenue_acc_id = fields.Many2one('account.account', related="company_id.commission_revenue_acc_id", readonly=False, string='Commission Revenue')
    receivable_clearing_acc_id = fields.Many2one('account.account', related="company_id.receivable_clearing_acc_id", readonly=False, string='Receivable Clearing')

    #Inventory

    inventory_stock_acc_id = fields.Many2one('account.account', related="company_id.inventory_stock_acc_id", readonly=False, string='Inventory Stock')
    inventory_payable_acc_id = fields.Many2one('account.account', related="company_id.inventory_payable_acc_id", readonly=False, string='Inventory Account Payable')
    inventory_transit_acc_id = fields.Many2one('account.account', related="company_id.inventory_transit_acc_id", readonly=False, string='Inventory In-Transit')
    unrealised_comm_acc_id = fields.Many2one('account.account', related="company_id.unrealised_comm_acc_id", readonly=False, string='Unrealized Commission')

    # GIFT SHOP CONFIG

    gift_payment_journal_id = fields.Many2one('account.journal', related="company_id.gift_payment_journal_id", readonly=False, string="Payment Journal", domain="[('type', '=', 'bank')]")
    gift_invoice_journal_id = fields.Many2one('account.journal', related="company_id.gift_invoice_journal_id", readonly=False, string="Invoice Journal", domain="[('type', '=', 'sale')]")

    # @api.model
    # def get_values(self):
    #     res = super(ResConfigSettings, self).get_values()
    #     params = self.env['ir.config_parameter'].sudo()
    #     sale_payment_journal_id = params.get_param('sale_payment_journal_id', default=False)
    #     topup_journal_id = params.get_param('topup_journal_id', default=False)
    #     topup_account_id = params.get_param('topup_account_id', default=False)
    #     topup_product_id = params.get_param('topup_product_id', default=False)
    #     advance_account_id = params.get_param('advance_account_id', default=False)
    #     con_vendor_account_id = params.get_param('con_vendor_account_id', default=False)
    #     comm_journal_id = params.get_param('comm_journal_id', default=False)
    #     redem_journal_id = params.get_param('redem_journal_id', default=False)
    #     revenue_processing_fee_account_id = params.get_param('revenue_processing_fee_account_id', default=False)
    #     deferred_receivable_id = params.get_param('deferred_receivable_id', default=False)
    #     sale_journal = params.get_param('sale_journal', default=False)
    #     receivable_journal_id = params.get_param('receivable_journal_id', default=False)
    #     deferred_journal_id = params.get_param('deferred_journal_id', default=False)
    #     sales_journal_id = params.get_param('sales_journal_id', default=False)
    #     inter_company_account_id = params.get_param('inter_company_account_id', default=False)
    #     inter_company_journal_id = params.get_param('inter_company_journal_id', default=False)
    #     ecom_deferred_receivable_id = params.get_param('ecom_deferred_receivable_id', default=False)
    #     ecom_deferred_journal_id = params.get_param('ecom_deferred_journal_id', default=False)
    #     ecom_sale_account_id = params.get_param('ecom_sale_account_id', default=False)
    #     ecom_sales_journal_id = params.get_param('ecom_sales_journal_id', default=False)
    #     ecom_revenue_processing_fee_account_id = params.get_param('ecom_revenue_processing_fee_account_id', default=False)
    #     normal_gift_sale_acc_id = params.get_param('normal_gift_sale_acc_id', default=False)
    #     white_label_sale_acc_id = params.get_param('white_label_sale_acc_id', default=False)
    #
    #     res.update(
    #         sale_payment_journal_id=int(sale_payment_journal_id),
    #         topup_journal_id=int(topup_journal_id),
    #         topup_account_id=int(topup_account_id),
    #         topup_product_id=int(topup_product_id),
    #         advance_account_id=int(advance_account_id),
    #         con_vendor_account_id=int(con_vendor_account_id),
    #         comm_journal_id=int(comm_journal_id),
    #         redem_journal_id=int(redem_journal_id),
    #         revenue_processing_fee_account_id=int(revenue_processing_fee_account_id),
    #         deferred_receivable_id=int(deferred_receivable_id),
    #         sale_journal=int(sale_journal),
    #         receivable_journal_id=int(receivable_journal_id),
    #         deferred_journal_id=int(deferred_journal_id),
    #         sales_journal_id=int(sales_journal_id),
    #         inter_company_account_id=int(inter_company_account_id),
    #         inter_company_journal_id=int(inter_company_journal_id),
    #         ecom_deferred_receivable_id=int(ecom_deferred_receivable_id),
    #         ecom_deferred_journal_id=int(ecom_deferred_journal_id),
    #         ecom_sale_account_id=int(ecom_sale_account_id),
    #         ecom_sales_journal_id=int(ecom_sales_journal_id),
    #         ecom_revenue_processing_fee_account_id=int(ecom_revenue_processing_fee_account_id),
    #         normal_gift_sale_acc_id=int(normal_gift_sale_acc_id),
    #         white_label_sale_acc_id=int(white_label_sale_acc_id),
    #     )
    #     return res
    #
    # def set_values(self):
    #     super(ResConfigSettings, self).set_values()
    #     self.env['ir.config_parameter'].sudo().set_param("sale_payment_journal_id", self.sale_payment_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("topup_account_id", self.topup_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("topup_journal_id", self.topup_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("topup_product_id", self.topup_product_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("advance_account_id", self.advance_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("con_vendor_account_id", self.con_vendor_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("comm_journal_id", self.comm_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("redem_journal_id", self.redem_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("revenue_processing_fee_account_id",
    #                                                      self.revenue_processing_fee_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("deferred_receivable_id", self.deferred_receivable_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("sale_journal", self.sale_journal.id)
    #     self.env['ir.config_parameter'].sudo().set_param("receivable_journal_id", self.receivable_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("deferred_journal_id", self.deferred_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("sales_journal_id", self.sales_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("inter_company_account_id", self.inter_company_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("ecom_deferred_receivable_id", self.ecom_deferred_receivable_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("ecom_deferred_journal_id", self.ecom_deferred_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("ecom_sale_account_id", self.ecom_sale_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("ecom_sales_journal_id", self.ecom_sales_journal_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("ecom_revenue_processing_fee_account_id", self.ecom_revenue_processing_fee_account_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("normal_gift_sale_acc_id", self.normal_gift_sale_acc_id.id)
    #     self.env['ir.config_parameter'].sudo().set_param("white_label_sale_acc_id", self.white_label_sale_acc_id.id)
