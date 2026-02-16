# -*- coding: utf-8 -*-
{
    'name': 'Tax Invoice Report',
    'version': '16.0.1.0.0',
    'summary': """Tax Invoice Reports""",
    'live_test_url': """https://youtu.be/NITjRN6a6Jc""",
    'author': 'Klystron Global',
    'company': 'Klystron Global',
    'maintainer': 'Klystron Global',
    'category': 'Reports',
    'website': "https://www.openhrms.com",
    'depends': ['base', 'account', 'ygg_report', 'kg_ygg_database'],
    'data': [
        'views/account_move_views.xml',
        'reports/invoice_report_temp.xml',

    ],
    'images': ['static/description/banner.png'],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
