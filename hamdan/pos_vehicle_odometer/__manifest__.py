{
    'name': 'Vehicle Odometer From POS',
    'version': '16.0.1.0.0',
    'category': 'Point of Sale',
    'depends': ['point_of_sale', 'kg_dunlop'],
    'data': [
        "data/mail_template.xml",
        "data/ir_crone_data.xml",
    ],
    'assets': {
        'point_of_sale.assets': [
            'pos_vehicle_odometer/static/src/css/pos.css',
            'pos_vehicle_odometer/static/src/js/product_create_popup.js',
            'pos_vehicle_odometer/static/src/js/product_create_button.js',
            'pos_vehicle_odometer/static/src/js/product_screen.js',
            'pos_vehicle_odometer/static/src/js/PaymentScreen.js',
            'pos_vehicle_odometer/static/src/js/pos_models.js',
            'pos_vehicle_odometer/static/src/xml/vehicle_create_button.xml',
            'pos_vehicle_odometer/static/src/xml/product_create_popup.xml',
            'pos_vehicle_odometer/static/src/xml/product_screen.xml'
        ]
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
}
