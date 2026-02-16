# -*- coding: utf-8 -*-
from odoo import fields, models, api
import json


class ResCompany(models.Model):
    _inherit = 'res.company'

    related_account_id = fields.Many2one('account.account',
                                            string="Related Account for Inter-Company fund Transfer",
                                            domain="[('deprecated', '=', False)]",
                                            help="This account will be used for intercompany fund transfer",
                                            required=False, company_dependent=True)

    account_receivable_id = fields.Many2one('account.account',
                                            string="Account Receivable",
                                            domain="[('account_type', '=', 'asset_receivable'), "
                                                   "('deprecated', '=', False)]",
                                            help="This account will be used instead of the default one as "
                                                 "the receivable account for the selected Company",
                                            required=False, company_dependent=True)
    account_payable_id = fields.Many2one('account.account',
                                         string="Account Payable",
                                         domain="[('account_type', '=', 'liability_payable'), "
                                                "('deprecated', '=', False)]",
                                         help="This account will be used instead of the default "
                                              "one as the payable account for the selected Company",
                                         required=False, company_dependent=True)
    journal_id = fields.Many2one('account.journal', "Journal for Inter company Transfer", company_dependent=True)


class CompanyAccount(models.Model):
    _name = 'company.accounts'
    _description = "Company Account"

    name = fields.Char("Name")
    company_id = fields.Many2one('res.company', "Company")
    account_id = fields.Many2one('account.account', "Account", company_dependent=True)
