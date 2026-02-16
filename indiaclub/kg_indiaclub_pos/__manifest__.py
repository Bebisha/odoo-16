{
    'name': 'IndiaClub Kg POS',
    'version': '16.0.1.0.0',

    'depends': ['base', 'point_of_sale','account','pos_restaurant'],

    'data': [
    	'security/ir.model.access.csv',
        'reports/report.xml',
        'reports/discount_summary_report.xml',
        'reports/cover_summary_report.xml',
        'reports/settlement_summary_report.xml',
        'reports/charge_summary_report.xml',
        'reports/void_report_template.xml',
        'reports/check_details_report.xml',
        'reports/check_summary_report.xml',
        'wizard/discount_summary_wizard.xml',
        'wizard/reporting_menu_view.xml',
        'wizard/cover_summary_wizard.xml',
        'wizard/settlement_summary_wizard.xml',
        'wizard/charge_summary_wizard.xml',
        'wizard/void_report_wizard.xml',
        'wizard/nc_check_details_wizard.xml',
        'wizard/check_summary_wizard.xml',
        'wizard/pos_details_views.xml',
        'views/report_salesdetails.xml',
        'views/pos_config.xml',
        'views/pos_session.xml',
        'views/account_move.xml',
        'views/pricelist_items_views.xml',
    ],

    'assets':{
        'point_of_sale.assets': [
                'kg_indiaclub_pos/static/src/js/db.js',
                'kg_indiaclub_pos/static/src/js/models.js',
                'kg_indiaclub_pos/static/src/js/Screens/PartnerListScreen/PartnerListScreen.js',
                'kg_indiaclub_pos/static/src/js/Screens/PaymentScreen/PaymentScreen.js',
                # 'kg_indiaclub_pos/static/src/js/Screens/TicketScreen/ControlButtons/InvoiceButton.js',
                'kg_indiaclub_pos/static/src/js/Screens/ProductScreen/ControlButtons/OrderSummary.js',
                'kg_indiaclub_pos/static/src/js/Screens/ProductScreen/ControlButtons/PoductWidget.js',
                'kg_indiaclub_pos/static/src/xml/Screens/ReceiptScreen/order_receipt_views.xml',
                'kg_indiaclub_pos/static/src/xml/multiprint.xml',
            ],
            },

    'author': 'Klystron',
    'website': 'https://odoo-community.org/',

    'installable': True,
    'application': True,
}