{
    'name': 'Order Tracking',
    'version': '16.0.1.0.0',
    'summary': 'Order Tracking',
    'sequence': 1,
    # 'category': 'Portal',
    'depends': [
        'base', 'website','stock'
    ],
    'data': [
        "views/order_tracking_views.xml",
        "data/order_tracking_menu.xml"
        # 'views/portal_template.xml',
        # 'views/vendor_registration_form_template.xml',
    ],
    # 'assets': {
    #     'web.assets_frontend': [
    #         'vendor_registration_portal/static/src/js/displayCountry.js']
    #
    # },
    'installable': True,
}
