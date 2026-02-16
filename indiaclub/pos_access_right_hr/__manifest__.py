{
    'name': 'POS Access Right',
    'version': '16.0.1.0.0',
    "category": 'Point of Sale',
    'summary': 'To Restrict POS features for cashiers',
    'description': 'This app allows you to enable or disable POS features '
                   'depending on the access rights granted to the cashiers',
    'author': 'Cybrosys Techno Solutions',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Techno Solutions',
    'depends': ['base', 'hr','pos_loyalty', 'point_of_sale', 'pos_hr',],
    'website': 'https://www.cybrosys.com/',
    'data': [
        'views/hr_employee_views.xml',
    ],
    'assets': {
        'point_of_sale.assets': [
            'pos_access_right_hr/static/src/js/models.js',
            'pos_access_right_hr/static/src/js/NumpadWidgetAccessRight.js',
            'pos_access_right_hr/static/src/js/ActionpadWidgetAccessRight.js',
            'pos_access_right_hr/static/src/js/Screen/ProductScreen/ControlButton/PromoCodeButton.js',
            'pos_access_right_hr/static/src/xml/NumpadWidgetAccessRight.xml',
            'pos_access_right_hr/static/src/xml/ActionpadWidgetAccessRight.xml'
        ],
    },
    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
