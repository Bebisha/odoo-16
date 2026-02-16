{
    'name': 'SaleOrder Dashboard',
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
    'depends': ['base', 'sale', 'hr'],
    'sequence': 98,
    'data': [
        'views/sale_dashboard.xml',

    ],
    'assets': {
        'web.assets_backend': [

            # 'js_dashboard/static/src/js/SaleSearchBar.js',
            # 'js_dashboard/static/src/xml/SaleSearchBarviews.xml',

            # 'js_dashboard/static/src/js/RemoveSaleOrder.js',
            # 'js_dashboard/static/src/xml/RemoveSaleOrderViews.xml',
            # 'js_dashboard/static/src/css/dashboar.css'

            # 'js_dashboard/static/src/js/ViewsSaleorder.js',
            # 'js_dashboard/static/src/xml/viewSaleOrder.xml',

            # 'js_dashboard/static/src/js/SaleCustomerRef.js',
            # 'js_dashboard/static/src/xml/SaleCustomerRefviews.xml',

            'js_dashboard/static/src/js/ColumnFieldSearch.js',
            'js_dashboard/static/src/xml/ColumnFieldSearchViews.xml',
        ],
    },
}
