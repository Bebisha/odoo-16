# -*- coding: utf-8 -*-
import logging
from ast import literal_eval

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class PropertyConfiguration(models.TransientModel):
    _inherit = 'res.config.settings'

    defualt_journal_id = fields.Many2one('account.journal', related='company_id.company_defualt_journal_id',  readonly=False,string='Default Journal')
    payment_journal_id = fields.Many2one('account.journal',related='company_id.company_payment_journal_id', readonly=False, string='Payment Journal')
    receipt_journal_id = fields.Many2one('account.journal',related='company_id.company_receipt_journal_id', readonly=False, string='Receipt Journal')
    revenue_journal_id = fields.Many2one('account.journal',related='company_id.company_revenue_journal_id',readonly=False,  string='Revenue Journal')
    bounce_journal_id = fields.Many2one('account.journal',related='company_id.company_bounce_journal_id', readonly=False, string='Bounce Journal')

    deffered_account_id = fields.Many2one('account.account',related='company_id.company_deffered_account_id', readonly=False, string='Deferred Account',
                                          domain=[('deprecated', '=', False)])
    revenue_account_id = fields.Many2one('account.account',related='company_id.company_revenue_account_id', readonly=False, string='Revenue Account',
                                         domain=[('deprecated', '=', False)])
    deposit_account_id = fields.Many2one('account.account',related='company_id.company_deposit_account_id', readonly=False, string='Deposit Recieved Account',
                                         domain=[('deprecated', '=', False)])
    deposit_pay_account_id = fields.Many2one('account.account',related='company_id.company_deposit_pay_account_id', readonly=False, string='Deposit Paid Account',
                                             domain=[('deprecated', '=', False)])
    cheque_account_id = fields.Many2one('account.account',related='company_id.company_cheque_account_id', readonly=False, string='Inward Account',
                                        domain=[('deprecated', '=', False)])
    advance_account_id = fields.Many2one('account.account',related='company_id.company_advance_account_id', readonly=False, string='Advance Account',
                                         domain=[('deprecated', '=', False)])
    bounce_account_id = fields.Many2one('account.account',related='company_id.company_bounce_account_id', readonly=False, string='Bank Charge A/c',
                                        domain=[('deprecated', '=', False)])
    cancel_account_id = fields.Many2one('account.account',related='company_id.company_cancel_account_id', readonly=False, string='Settlemtn Account',
                                        domain=[('deprecated', '=', False)])
    prepaid_account_id = fields.Many2one('account.account',related='company_id.company_prepaid_account_id', readonly=False, string='Prepaid Rent A/c',
                                         domain=[('deprecated', '=', False)])
    payment_account_id = fields.Many2one('account.account',related='company_id.company_payment_account_id', readonly=False, string='Outward Account',
                                         domain=[('deprecated', '=', False)])
    cost_account_id = fields.Many2one('account.account',related='company_id.cost_account_id',readonly=False, string='Cost Account',
                                      domain=[('deprecated', '=', False)])
    comm_recvd_id = fields.Many2one('account.account',related='company_id.company_comm_recvd_id', readonly=False, string='Comm Received',
                                    domain=[('deprecated', '=', False)])
    comm_paid_id = fields.Many2one('account.account',related='company_id.company_comm_paid_id', readonly=False, string='Comm Paid',
                                   domain=[('deprecated', '=', False)])
    real_estate = fields.Boolean(related='company_id.real_estate')

    payment_user_id = fields.Many2one('res.users',related='company_id.company_payment_user_id', readonly=False, string='Payment Responsible')
    task_user_id = fields.Many2one('res.users',related='company_id.company_task_user_id', readonly=False, string='Admin Responsible')
    issue_user_id = fields.Many2one('res.users',related='company_id.company_issue_user_id', readonly=False, string='Accounts Responsible')

    admincharges_product_id = fields.Many2one('product.product',related='company_id.company_admincharges_product_id', readonly=False, string='Admin Charges')

    agreement_journal_id = fields.Many2one('account.journal',related='company_id.company_agreement_journal_id', readonly=False, string='Agreement Journal')
    agreement_pay_journal_id = fields.Many2one('account.journal',related='company_id.company_agreement_pay_journal_id', readonly=False, string='Payment Journal')
    agreement_receipt_journal_id = fields.Many2one('account.journal',related='company_id.company_agreement_receipt_journal_id', readonly=False, string='Receipt Journal')
    agreement_costing_journal_id = fields.Many2one('account.journal',related='company_id.company_agreement_costing_journal_id', readonly=False, string='Costing Journal')
    settlement_journal_id = fields.Many2one('account.journal',related='company_id.company_settlement_journal_id', readonly=False, string='Settlement Journal')
    agreement_advance_account_id = fields.Many2one('account.account',related='company_id.company_agreement_advance_account_id', readonly=False, string='Advance Account')
    cheque_replacement = fields.Boolean(string='Cheque Replacement',related='company_id.company_cheque_replacement')
    property_location_id = fields.Many2one('stock.location',related='company_id.company_property_location_id', readonly=False, string='Property Location')

    # def set_values(self):
    #     res = super(PropertyConfiguration, self).set_values()
    #     self.env['ir.config_parameter'].set_param('property_management.defualt_journal_id', self.defualt_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.payment_journal_id', self.payment_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.receipt_journal_id', self.receipt_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.revenue_journal_id', self.revenue_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.bounce_journal_id', self.bounce_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.deffered_account_id',
    #                                               self.deffered_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.revenue_account_id', self.revenue_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.deposit_account_id', self.deposit_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.deposit_pay_account_id',
    #                                               self.deposit_pay_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.cheque_account_id', self.cheque_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.advance_account_id', self.advance_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.bounce_account_id', self.bounce_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.cancel_account_id', self.cancel_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.prepaid_account_id', self.prepaid_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.payment_account_id', self.payment_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.cost_account_id', self.cost_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.comm_recvd_id', self.comm_recvd_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.comm_paid_id', self.comm_paid_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.payment_user_id', self.payment_user_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.task_user_id', self.task_user_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.issue_user_id', self.issue_user_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.admincharges_product_id',
    #                                               self.admincharges_product_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.agreement_journal_id',
    #                                               self.agreement_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.agreement_pay_journal_id',
    #                                               self.agreement_pay_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.agreement_receipt_journal_id',
    #                                               self.agreement_receipt_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.agreement_costing_journal_id',
    #                                               self.agreement_costing_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.settlement_journal_id',
    #                                               self.settlement_journal_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.agreement_advance_account_id',
    #                                               self.agreement_advance_account_id.id)
    #     self.env['ir.config_parameter'].set_param('property_management.cheque_replacement', self.cheque_replacement)
    #     self.env['ir.config_parameter'].sudo().set_param("property_location_id", self.property_location_id.id)
    #     return res
    #
    # def get_values(self):
    #     res = super(PropertyConfiguration, self).get_values()
    #     get_param = self.env['ir.config_parameter'].sudo().get_param
    #     res['defualt_journal_id'] = int(get_param('property_management.defualt_journal_id'))
    #     res['payment_journal_id'] = int(get_param('property_management.payment_journal_id'))
    #     res['receipt_journal_id'] = int(get_param('property_management.receipt_journal_id'))
    #     res['revenue_journal_id'] = int(get_param('property_management.revenue_journal_id'))
    #     res['bounce_journal_id'] = int(get_param('property_management.bounce_journal_id'))
    #     # res['deffered_account_id'] = int(get_param('property_management.deffered_account_id'))
    #     res['deffered_account_id'] = int(get_param('property_management.deffered_account_id'))
    #     res['revenue_account_id'] = int(get_param('property_management.revenue_account_id'))
    #     res['deposit_account_id'] = int(get_param('property_management.deposit_account_id'))
    #     res['deposit_pay_account_id'] = int(get_param('property_management.deposit_pay_account_id'))
    #     res['cheque_account_id'] = int(get_param('property_management.cheque_account_id'))
    #     res['advance_account_id'] = int(get_param('property_management.advance_account_id'))
    #     res['bounce_account_id'] = int(get_param('property_management.bounce_account_id'))
    #     res['cancel_account_id'] = int(get_param('property_management.cancel_account_id'))
    #     res['prepaid_account_id'] = int(get_param('property_management.prepaid_account_id'))
    #     res['payment_account_id'] = int(get_param('property_management.payment_account_id'))
    #     res['cost_account_id'] = int(get_param('property_management.cost_account_id'))
    #     res['comm_recvd_id'] = int(get_param('property_management.comm_recvd_id'))
    #     res['comm_paid_id'] = int(get_param('property_management.comm_paid_id'))
    #     res['payment_user_id'] = int(get_param('property_management.payment_user_id'))
    #     res['task_user_id'] = int(get_param('property_management.task_user_id'))
    #     res['issue_user_id'] = int(get_param('property_management.issue_user_id'))
    #     res['admincharges_product_id'] = int(get_param('property_management.admincharges_product_id'))
    #     res['agreement_journal_id'] = int(get_param('property_management.agreement_journal_id'))
    #     res['agreement_pay_journal_id'] = int(get_param('property_management.agreement_pay_journal_id'))
    #     res['agreement_receipt_journal_id'] = int(get_param('property_management.agreement_receipt_journal_id'))
    #     res['agreement_costing_journal_id'] = int(get_param('property_management.agreement_costing_journal_id'))
    #     res['settlement_journal_id'] = int(get_param('property_management.settlement_journal_id'))
    #     res['agreement_advance_account_id'] = int(get_param('property_management.agreement_advance_account_id'))
    #     res['cheque_replacement'] = get_param('property_management.cheque_replacement')
    #     res['property_location_id'] = int(get_param('property_location_id'))
    #     return res


class Company(models.Model):
    _inherit = 'res.company'

    company_defualt_journal_id = fields.Many2one('account.journal', string='Default company Journal')
    company_payment_journal_id = fields.Many2one('account.journal', string='Payment Journal')
    company_receipt_journal_id = fields.Many2one('account.journal', string='Receipt Journal')
    company_revenue_journal_id = fields.Many2one('account.journal', string='Revenue Journal')
    company_bounce_journal_id = fields.Many2one('account.journal', string='Bounce Journal')

    company_deffered_account_id = fields.Many2one('account.account', string='Deferred Account',
                                          domain=[('deprecated', '=', False)])
    company_revenue_account_id = fields.Many2one('account.account', string='Revenue Account',
                                         domain=[('deprecated', '=', False)])
    company_deposit_account_id = fields.Many2one('account.account', string='Deposit Recieved Account',
                                         domain=[('deprecated', '=', False)])
    company_deposit_pay_account_id = fields.Many2one('account.account', string='Deposit Paid Account',
                                             domain=[('deprecated', '=', False)])
    company_cheque_account_id = fields.Many2one('account.account', string='Inward Account',
                                        domain=[('deprecated', '=', False)])
    company_advance_account_id = fields.Many2one('account.account', string='Advance Account',
                                         domain=[('deprecated', '=', False)])
    company_bounce_account_id = fields.Many2one('account.account', string='Bank Charge A/c',
                                        domain=[('deprecated', '=', False)])
    company_cancel_account_id = fields.Many2one('account.account', string='Settlemtn Account',
                                        domain=[('deprecated', '=', False)])
    company_prepaid_account_id = fields.Many2one('account.account', string='Prepaid Rent A/c',
                                         domain=[('deprecated', '=', False)])
    company_payment_account_id = fields.Many2one('account.account', string='Outward Account',
                                         domain=[('deprecated', '=', False)])
    cost_account_id = fields.Many2one('account.account', string='Cost Account',
                                      domain=[('deprecated', '=', False)])
    company_comm_recvd_id = fields.Many2one('account.account', string='Comm Received',
                                    domain=[('deprecated', '=', False)])
    company_comm_paid_id = fields.Many2one('account.account', string='Comm Paid',
                                   domain=[('deprecated', '=', False)])

    company_payment_user_id = fields.Many2one('res.users', string='Payment Responsible')
    company_task_user_id = fields.Many2one('res.users', string='Admin Responsible')
    company_issue_user_id = fields.Many2one('res.users', string='Accounts Responsible')

    company_admincharges_product_id = fields.Many2one('product.product', string='Admin Charges')

    company_agreement_journal_id = fields.Many2one('account.journal', string='Agreement Journal')
    company_agreement_pay_journal_id = fields.Many2one('account.journal', string='Payment Journal')
    company_agreement_receipt_journal_id = fields.Many2one('account.journal', string='Receipt Journal')
    company_agreement_costing_journal_id = fields.Many2one('account.journal', string='Costing Journal')
    company_settlement_journal_id = fields.Many2one('account.journal', string='Settlement Journal')
    company_agreement_advance_account_id = fields.Many2one('account.account', string='Advance Account')
    company_cheque_replacement = fields.Boolean(string='Cheque Replacement')
    company_property_location_id = fields.Many2one('stock.location', 'Property Location')
