# -*- coding: utf-8 -*-
# Copyright (C) Klystron Global LLC
# All Rights Reserved


{
    'name': "Inventory Adjustment",
    'summary': """
        Inventory Adjustment with more options""",
    'description': """
        Restrict Menu Items from Specific Users""",
    'author': '',
    'maintainer': '',
    'website': "",
    'images': [],
    'category': 'Inventory',
    'version': "16.0.1.0.0",
    'license': 'AGPL-3',
    'depends': [
        'base','stock'
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/stock_inventory.xml',
    ],
}
