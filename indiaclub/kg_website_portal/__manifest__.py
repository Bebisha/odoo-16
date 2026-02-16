# -*- coding: utf-8 -*-
{
    'name': 'India Club Website Portal',
    'version': '16.0.1.0.0',
    'category': 'website',
    'depends': [
        'membership',
        'base',
        'website',
        'web', 'kg_membership'
    ],
    'data': [
        'views/main_menu.xml',
        'views/member_lines.xml',
        'views/membership_form_page.xml',
    ],
    'author': 'Klystron',
    'website': 'https://odoo-community.org/',
    'license': 'AGPL-3',
    'assets': {
        'web.assets_frontend':
            [
                'kg_website_portal/static/src/js/membership_renewal.js',
                'kg_website_portal/static/src/js/form.js',
                'kg_website_portal/static/src/css/portal_renewal.css',
            ], },

    'installable': True,
    'application': True,
}
