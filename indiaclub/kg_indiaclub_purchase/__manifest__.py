# -*- coding: utf-8 -*-
{
    'name': "IndiaClub Kg Purchase",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': "16.0.1.0.0",

    # any module necessary for this one to work correctly
    'depends': ['base', 'purchase', 'purchase_requisition', 'stock'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'data/sequence.xml',
        'data/activity_data.xml',
        'data/server_action.xml',

        'report/purchase_order_report.xml',
        'report/report.xml',

        'wizard/purchase_order_history_wizard.xml',

        'views/purchase_requisition_views.xml',
        'views/purchase_order_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_company_view.xml',
    ],
}
