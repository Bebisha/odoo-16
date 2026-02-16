# -*- coding: utf-8 -*-
#############################################################################
#
#    Klystron Global.

#    Copyright (C) 2023-TODAY Klystron Global(<https://www.klystronglobal.com>)
#    Author:  Klystron Global(<https://www.klystronglobal.com>)
#
#############################################################################

{
    'name': "Load Advance Payment Allocation",
    'version': '16.0.1.0.0',
    'summary': 'Load customer invoice automatically on payment',
    'description': 'Load customer invoice automatically on payment',
    'depends': ['base', 'account', 'kg_pinnacle_accounting'],
    'author': 'Klystron Global',
    'company': 'Klystron Global',
    'website': 'https://www.klystronglobal.com',
    'maintainer': "Ashvad",
    'category': 'Tools',

    'data': [
        'security/ir.model.access.csv',
        'views/inherit_invoice.xml',
        'wizard/payment_allocation_wizard.xml',
    ],

    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False
}
