# -*- coding: utf-8 -*-


{
    'name': 'IndiaClub Kg Events',
    'version': '16.0.1.0.0',
    'category': 'Sales',
    'depends': [
        'membership',
        'sale_subscription',
        'event', 'mail','kg_membership','account','kg_indiaclub_accounting'
    ],
    'data': [
        'security/event_security.xml',
        'security/ir.model.access.csv',
        'data/mail_templates.xml',
        'data/scheduler_templates.xml',
        'data/event_sequence.xml',
        'data/activity_data.xml',

        'report/function_prospectus.xml',
        'report/event_monthly_report.xml',
        'report/report.xml',

        'wizards/kg_event_cancel_wizard.xml',
        'wizards/kg_event_postpone_wizard.xml',
        'wizards/kg_register_payment_wizard.xml',
        'wizards/event_monthly_report_wizard_views.xml',
        'wizards/supervisor_wizard_views.xml',

        'views/kg_events_view.xml',
        'views/kg_event_menus.xml',
        'views/kg_events_booking_views.xml',
        # 'views/events_booking_portal.xml',
        'views/venue_booking_portal.xml',
        'views/res_config_settings_view.xml',
        'views/account_payment_view.xml',
        'views/accont_tax_views.xml',
        'views/res_partner_views.xml',
        'views/account_move_view.xml',

    ],
    'assets': {
        'web.assets_backend':[
            'kg_events/static/src/components/tax_totals/tax_totals.js',
        ],
        'web.assets_frontend': [
            'kg_events/static/src/js/event_booking.js',
            'kg_events/static/src/js/event_validation.js',
            'kg_events/static/src/css/portal_application.css',
            # 'kg_membership/static/src/js/membership_renewal.js',
        ],
    },
    'author': 'Klystron',
    'website': 'https://odoo-community.org/',
    'license': 'AGPL-3',

    'installable': True,
    'application': True,
}
