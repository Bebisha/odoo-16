{
    'name': "Book Details",
    'version': '16.0.1.0.0',
    'depends': ['base', 'stock', 'account'],
    'author': "Klystron Gobal",
    'maintainer': "Bebisha",
    'category': "Category",
    'data': [
        'security/ir.model.access.csv',
        'security/scholar_manage_group.xml',
        'security/user_reservation.xml',

        'data/ir_cron_experation_state.xml',
        'data/product_reservation_sequence_number.xml',
        'data/book_details_serial_number.xml',
        'views/books_menu.xml',
        'views/books_details_views.xml',
        'views/res_partner_views.xml',
        'views/product_product_inherit_views.xml',
        'views/product_reservation_views.xml',
        'wizard/report_wizard_views.xml',
        'report/report_pdf_views.xml',
        'report/report_pdf_template_views.xml',

    ],
    "assets": {
        "web.assets_backend": [
            "travels_management/static/src/js/action_manager.js",
        ],
    },
        'sequence': -90,
        'installable': True,
        'application': True,
    }
