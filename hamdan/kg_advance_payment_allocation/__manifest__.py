# -*- coding: utf-8 -*-

{
    'name': 'Advance Payment Allocation ',
    'version': '15.0.1.0.0',
    'license': 'LGPL-3',
    'category': 'Accounting',
    "sequence": 1,
    'summary': 'Managing Payments and Reconcilation ',
    'complexity': "easy",
    'author': 'Klystron Global',
    'price':10.00,
    'currency':'USD',
    'depends': ['base', 'account',],
    'data': [

        'security/ir.model.access.csv',
        'data/seq.xml',
        'views/inherit_invoice.xml',
        'views/payment_allocation_wizard.xml',
        'views/account_journal_view.xml',

    ],
    'images':  ['static/description/logo.png'],


    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
