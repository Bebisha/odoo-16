# -*- coding: utf-8 -*-
{
    'name': "KG PROJECT ESTIMATION",
    'summary': """
        Cutomization of project""",

    'description': """
        Cutomization of Project
    """,
    'author': "ANAL JOY",
    'website': "https://www.klystronglobal.com",
    'category': 'Project',
    'version': '16.0.0.0',
    'depends': ['base', 'kg_crm'],
    'data': [
        'security/ir.model.access.csv',
        'views/project_view.xml',
        'wizard/purchase_details.xml',
        # 'views/views.xml',
    ],
}
