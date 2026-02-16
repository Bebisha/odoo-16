# -*- coding: utf-8 -*-
{
    'name': "IndiaClub Kg Training",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': "16.0.1.0.0",

    # any module necessary for this one to work correctly
    'depends': ['base', 'mail', 'product'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'data/sequence.xml',

        'views/menuitem_views.xml',
        'views/trainer_views.xml',
        'views/training_courses_views.xml',
        'views/training_fees_views.xml',
        'views/training_request_form_views.xml',
        'views/training_slots_views.xml',
        'views/training_type_views.xml',
    ],
    'Application': True,
}
