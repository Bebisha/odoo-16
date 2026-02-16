# -*- coding: utf-8 -*-
{
    "name": "Odoo Dormakaba",
    "summary": """KG Odoo Dormakaba""",
    "category": "Website",
    "version": "1.0.0",
    "author": "Klystron Global",
    "license": "Other proprietary",
    "website": "https://klystronglobal.com",
    "depends": ['web', 'base'],
    "data": [
    ],
    "price": 149,
    'http_routing_controllers': ['kg_odoo_turnstyles.controllers.SessionTimeoutController'],
    "application": True,
    "installable": True,
    "auto_install": False,
}
