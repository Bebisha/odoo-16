{
    'name': "Travels Management",
    'version': '16.0.1.0.0',
    'Mainteaner': "Bebisha",
    'author': "Klystron Gobal",
    'depends': ['base'],
    'data': [

        'security/ir.model.access.csv',
        'security/security_groups.xml',
        'data/booking_reference.xml',
        'data/configuration_service_types_tour_packages.xml',
        'data/booking_ir_cron_experation_state.xml',
        'views/travels_management_menu.xml',
        'views/travel_management_views.xml',
        'views/service_types_views.xml',
        'views/configuration_vehicle_views.xml',
        'views/tour_packages_views.xml',

        'wizard/travel_management_report_wizard_views.xml',
        'report/travel_mangement_wizard_pdf_report.xml',
        'report/travel_mangement_wizard_pdf_report_template.xml',
    ],
    "assets": {
        "web.assets_backend": [
            "travels_management/static/src/js/action_manager.js",
        ],
    },
    'sequence': -98,
    'installable': True,
    'application': True,
    'auto_install': False,
}
