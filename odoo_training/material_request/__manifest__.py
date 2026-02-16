{
    'name': "Material Request",
    'version': '16.0.1.0.0',
    'Mainteaner': "Bebisha",
    'author': "Klystron Gobal",
    'sequence': -96,
    'depends': ['base', 'stock', 'purchase'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'data': [
        'security/ir.model.access.csv',
        'security/security_group.xml',
        'wizard/purchase_order_views.xml',
        'wizard/internal_transfer_views.xml',
        'data/sequence_number.xml',
        'views/material_request_menu.xml',
        'views/material_request_views.xml',

    ]
}
