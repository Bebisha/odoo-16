# -*- coding: utf-8 -*-


{
    'name': 'IndiaClub Kg Booking',
    'version': '16.0.1.0.0',
    'category': 'Sales',
    'depends': [
        'membership',
        'mail',
        'sale_management',
        'sale',
        'web',
        'sale_subscription',
        
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/groups.xml',
        'data/sequence.xml',
        'data/booking_expiry_cron.xml',
        'data/booking_templates.xml',
        # 'data/member_category_demo.xml',
        'wizards/booking_penality_view.xml',
        'wizards/fine_warning.xml',
        'reports/kg_booking_reports.xml',
        'reports/booking_penality_report.xml',
        # 'views/court_booking_portal.xml',
        'views/member_booking_view.xml',
        'views/sports_slots_views.xml',
        'views/activity_schedule_views.xml',
        'views/res_config_settings_views.xml',
        'views/court_blocking.xml',
        # 'views/account_move.xml',
        'views/sale_order.xml',
        'views/kg_booking_menus.xml',

    ],
    'assets': {
        'web.assets_frontend': [
            # 'kg_booking/static/src/js/court_booking.js',
        ],

    },
    'author': 'Klystron',
    'website': 'https://odoo-community.org/',
    'license': 'AGPL-3',

    'installable': True,
    'application': True,
}
