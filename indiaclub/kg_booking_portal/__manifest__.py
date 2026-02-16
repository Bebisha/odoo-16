# -*- coding: utf-8 -*-
{
    'name': 'India Club Court Booking Portal',
    'version': '16.0.1.0.0',
    'category': 'website',
    'depends': ['portal', 'kg_booking','website'],
    'data': [
        'security/security_groups.xml',
        'data/data.xml',
        'views/booking_form_template.xml',
        'views/member_approval_views.xml',
        'views/menu_portal_views.xml',
    ],
    'author': 'Klystron',
    'website': 'https://odoo-community.org/',
    'license': 'AGPL-3',
    'assets': {
        'web.assets_frontend':
            [
                'kg_booking_portal/static/src/js/booking_form.js',
                'kg_booking_portal/static/src/js/availability_booking_form.js',
                'kg_booking_portal/static/src/css/style.css',
            ],
    },

    'installable': True,
    'application': True,
}
