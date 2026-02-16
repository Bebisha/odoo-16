# -*- coding: utf-8 -*-

{
    'name': 'Pos Receipt A4',
    'version': '1.0',
    'sequence': 3,
    'category': 'Sales/Point of Sale',
    'summary': 'A4 Pos Receipt ',
    'description': """
    Print A4 receipt inside POS
    ===========================
    
    Option to print A4 receipt alongside your old receipt
    
    """,
    'depends': ['base', 'point_of_sale'],
    "assets": {
        "point_of_sale.assets": [
            "pos_receipt_a4/static/src/js/**/*.js",
            "pos_receipt_a4/static/src/xml/**/*.xml",
        ],
    },
    'application': True,
    'installable': True,
}
