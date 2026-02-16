# -*- coding: utf-8 -*-

{
    'name': "Supplier Audit Management",
    'version': '16.0.1.12.13',
    'summary': """
        Supplier Audit Management""",
    'description': """ """,
    'author': "Klystron Global",
    'website': "http://www.klystronglobal.com",
    'depends': ['base', 'portal',  'account', 'website'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'reports/report.xml',
        'data/data.xml',
        'views/res_partner_view.xml',
        'views/res_config_settings_views.xml',
        'views/food_prod_categ_view.xml',
        'views/supplier_audit_view.xml',
        'views/audit_checklist_view.xml',
        'views/menu_view.xml',
        'views/capa_portal_view.xml',
        'views/audit_portal_views.xml',
        'reports/report_template.xml'
    ],
    'assets': {
        'web.assets_backend':
            [
                'kg_supplier_audit/static/src/xml/template.xml',
                'kg_supplier_audit/static/src/js/graph_chart.js'
            ]
        ,
        'web.assets_common':
            [
                'kg_supplier_audit/static/src/lib/Chart.js',
                'kg_supplier_audit/static/src/lib/CanvasJS.js'
            ],
        'web.assets_frontend':
            [
                'kg_supplier_audit/static/src/js/document.js',
                'kg_supplier_audit/static/src/js/supplier_capa.js',
                'kg_supplier_audit/static/src/js/customer_capa.js',
                'kg_supplier_audit/static/src/scss/audit.scss',
            ],

    },
    'installable': True,
}
