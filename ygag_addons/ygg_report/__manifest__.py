# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'YGG Reports',
    'version': '16.0.0',
    'category': 'Customization',
    'description': 'YGG Reports',
    'summary': 'Customization',
    'sequence': '13',
    'author': 'Sumayya',
    'depends': ['base', 'sale_stock', 'sale_management', 'account','sale','kg_ygg_database'],
    'demo': [],
    'data': [
            'security/ir.model.access.csv',

            'report/ygg_so_temp.xml',
            'report/proforma_temp.xml',
            # 'report/report_customer_balance_summary.xml',

            'views/res_partner_bank_views.xml',
            'views/sale_order_views.xml',

            'wizard/paid_customer_wizard.xml',
            'wizard/journal_report_wizard.xml',
            'wizard/top_client_wizard.xml',
            'wizard/top_merchant_purchase_view.xml',
            'wizard/top_merchant_payment_view.xml',
            'wizard/paid_vendor_invoice.xml',
            'wizard/vendor_balance_summary.xml',
            'wizard/customer_balance_summary.xml',
            'wizard/realized_gain_report.xml',
            'wizard/unrealized_gain_report.xml',
            'wizard/gl_analysis_report.xml',
            'wizard/cash_bank_analysis.xml',

    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'AGPL-3',
}
