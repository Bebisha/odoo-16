{
    'name': "Sale Purchase inheriti",
    'version': '16.0.1.0.0',
    'Mainteaner': "Bebisha",
    'author': "Klystron Gobal",
    'sequence': -97,
    'depends': ['sale','purchase','account','web_approval'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'data': [
        'views/sale_order_views.xml',
        'views/purchase_order_views.xml',
        'views/account_move_views.xml',
        'views/res_partner_views.xml',
    ]
}
