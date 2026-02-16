# -*- coding: utf-8 -*-
{
    'name': "KG PINNACLE PROJECT",
    'summary': """
        Cutomization of project""",

    'description': """
        Cutomization of crm
    """,
    'author': "Klystronglobal",
    'website': "https://www.klystronglobal.com",
    'category': 'CRM',
    'version': '16.0.0.0',
    'depends': ['project', 'base_setup', 'hr_timesheet','sale_timesheet','kg_crm'],
    'data': [

        'security/security_group.xml',
        'data/activity.xml',
        'views/views.xml',
    ],
}
