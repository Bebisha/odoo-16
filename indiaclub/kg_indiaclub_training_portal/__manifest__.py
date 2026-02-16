# -*- coding: utf-8 -*-
{
    'name': "IndiaClub Kg Training Portal",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': "16.0.1.0.0",

    # any module necessary for this one to work correctly
    'depends': ['base', 'website', 'kg_indiaclub_training'],

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',

        'data/website_data.xml',

        'views/training_request_portal.xml',
    ],

    'assets': {
        'web.assets_frontend':
            [
                'kg_indiaclub_training_portal/static/src/js/condition.js',
            ], },

    'Application': True,
}
