# -*- coding: utf-8 -*-

{
    'name': 'KG Delivery',
    'category': 'Stock',
    'summary': 'This module will create single invoice for multiple delivery orders.',
    'version': '16.0',
    'website': '',
    'author': '',
    'description': 'Create single invoice for multiple delivery orders',
    'license': "AGPL-3",
    'depends': ['account', 'stock', 'sale','web_approval'],
    'data': [
        'security/ir.model.access.csv',

        'views/stock_picking.xml',

        'wizard/grn_details_wizard.xml',
        'report/delivery_slip.xml',
    ],
    "images": ['static/description/icon.png'],
    'installable': True,
}
