# -*- coding: utf-8 -*-

{
    'name': 'Tax Invoice Report',
    'version': '16.0.2.0.2',
    'category': 'Tax Invoice Report',
    'description': 'Tax Invoice Report For Odoo 16',
    'summary': 'Tax Invoice Report For Odoo 16',
    'sequence': '1',
    'author': 'Klystron Global',
    'license': 'LGPL-3',
    'company': 'Klystron Global',
    'maintainer': 'Klystron Global',
    'support': '',
    'website': '',
    'depends': ['base','account','kg_membership','web'],

    'data': [
        'data/tax_inv_paperformat.xml',
        'data/tax_credit_paperformat.xml',
        'data/invoice_print.xml',
        'report/report.xml',
        'report/tax_invoice_report.xml',
        'report/member_tax_invoice.xml',
        'report/tax_credit_note_report.xml',
        'report/tax_invoice_events.xml',
        'views/account_payment.xml',

    ],

    'installable': True,
    'application': False,
    'auto_install': False,
    'images': ['static/description/banner.gif'],
}
