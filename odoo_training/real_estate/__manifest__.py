{
    'name': "Real Estate",
    'version': '16.0.1.0.0',
    'Mainteaner': "Bebisha",
    'author': "Klystron Gobal",
    'sequence' : -100,
    'depends': ['base','mail'],
    'installable': True,
    'application': True,
    'auto_install': False,

    'data': [
        'security/ir.model.access.csv',
        'views/real_estate_menu.xml',
        'views/kg_real_estate_users_views.xml',
        'views/kg_real_estate_properties_offer_views.xml',
        'views/kg_real_estate_advertisement_properties_views.xml',
        'views/kg_real_estate_property_tags.xml',
        'views/kg_real_estate_property_type.xml',


    ]

}
