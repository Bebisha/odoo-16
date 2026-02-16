# -*- coding: utf-8 -*-
# This module and its content is copyright of Technaureus Info Solutions Pvt. Ltd.
# - © Technaureus Info Solutions Pvt. Ltd 2022. All rights reserved.
{
    'name': 'POS Cashier and Salesperson',
    'version': '16.0.0.1',
    'category': 'Point Of Sale',
    'summary': '''
        Show POS Cashier and salesperson separately.
    ''',
    'sequence': 1,
    'author': 'Technaureus Info Solutions Pvt. Ltd.',
    'website': 'http://www.technaureus.com/',
    'price': 30,
    'currency': 'EUR',
    'license': 'Other proprietary',
    'depends': ['point_of_sale', 'pos_hr'],
    'data': [
        'views/pos_order_view.xml',
        'views/report_pos_order.xml',
    ],
    'assets': {
        'point_of_sale.assets': [
            'pos_cashier/static/src/js/db.js',
            'pos_cashier/static/src/js/models.js',
            'pos_cashier/static/src/js/useSelectEmployee.js',
            'pos_cashier/static/src/js/SalesPersonName.js',
            'pos_cashier/static/src/xml/SalesPersonName.xml',
        ],
        'web.assets_qweb': [
        ],
    },
    'images': ['images/pos_screenshot.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'live_test_url': 'https://www.youtube.com/watch?v=1PiPIrBKRGQ'
}
