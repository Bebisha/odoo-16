# -*- coding: utf-8 -*-
{
    'name': "KG Bank Reconcilation Module",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': '16.00.00',

    # any module necessary for this one to work correctly
    'depends': ['base','account','membership','account_batch_payment'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/bank_statement_view.xml',
        'report/bank_statement_reconciliation_template.xml',
        'report/report.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
    ],
}