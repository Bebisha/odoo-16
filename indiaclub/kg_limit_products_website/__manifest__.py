# -*- coding: utf-8 -*-


{
    'name': 'Kg Product Limits',
    'version': '16.0.1.0.0',
    'depends': [
        'membership','base','product',
        'website','website_sale'
    ],
    'data': [
        'views/partner.xml',
        'views/error_template.xml',


    ],
    'assets': {
        'web.assets_frontend': [
            # 'kg_sale/static/src/css/line.css',
            'kg_limit_products_website/static/src/js/cart_limit.js',

        ],
    },

    'author': 'Klystron',
    'website': 'https://odoo-community.org/',
    'license': 'AGPL-3',

    'installable': True,
    'application': True,
}
