# -*- coding: utf-8 -*-
{
    'name': "IndiaClub Kg Accounting",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': "16.0.1.0.0",

    # any module necessary for this one to work correctly
    'depends': ['base', 'web', 'account', 'account_accountant','account_asset','account_reports','stock','event','kg_membership'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'data/sequence.xml',
        'data/profit_and_loss_summary.xml',
        'data/food_and_beverage_report.xml',
        'data/account_report_actions.xml',
        'data/menuitems.xml',

        'report/report.xml',
        'report/journal_voucher_report.xml',
        'report/chart_of_account_report.xml',
        'report/daily_payment_report.xml',
        'report/payment_receipt_report.xml',
        'report/report_invoice.xml',
        'report/payment_receipt_fnb_report.xml',

        'views/account_move_views.xml',
        'views/account_payment.xml',
        'views/asset_location_views.xml',
        'views/res_partner_bank_view.xml',

        'wizard/journal_voucher_wizard.xml',
        'wizard/daily_payment_wizard.xml',
        'wizard/reporting_menuitem_views.xml',
        'wizard/chart_of_account_wizard.xml',


    ],
    'assets':{'web.assets_backend':
        [
            # 'kg_indiaclub_accounting/static/src/js/account_report.js',
        ],}
}
