{
    'name': 'Sale Dashboard',
    'version': "16.0.1.0.0",
    'license': 'LGPL-3',
    'category': 'SALE',
    'Mainteaner': "Bebisha",
    'author': "Klystron Gobal",
    'installable': True,
    'application': True,
    'auto_install': False,
    'description': "",
    'website': 'http://www.bistasolutions.com',
    'depends': ['base', 'sale', 'board'],
    'sequence': 97,
    'data': [
        'views/dashboard_views.xml',

    ],
    'assets': {
        'web.assets_backend': [
            'sale_dashboard/static/src/js/SaleDashboard.js',
            'sale_dashboard/static/src/xml/SaleDashboard.xml',
            # 'sale_dashboard/static/src/js/Chart.js',
            # 'sale_dashboard/static/src/xml/Chart.xml'

        ],
    },
}
