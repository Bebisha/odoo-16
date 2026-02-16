# -*- coding: utf-8 -*-
{
    'name': 'KG Sale reports',
    'version': '16.1.1',
    'category': 'Report',
    'depends': ['sale','account','kg_ygg_database'],
    'data': [

        'security/ir.model.access.csv',

        'reports/list_products_excel_report.xml',

        'wizard/proforma_report_wizard.xml',
    ],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False
}
