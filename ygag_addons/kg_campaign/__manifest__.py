# -*- coding: utf-8 -*-

# Klystron Global LLC
# Copyright (C) Klystron Global LLC
# All Rights Reserved
# https://www.klystronglobal.com/

{
    'name': 'KG Campaign',
    'version': '17.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['base', 'marketing_automation', 'contacts', 'crm'],
    'category': '',
    'author': 'Klystron Global',
    'maintainer': 'Klystron Global',
    'website': "www.klystronglobal.com",
    'application': True,
    'data': [
        'views/campaign_inherit.xml',
        'data/campaign_data.xml',
    ],
    "installable": True,
    'demo': [],
}
