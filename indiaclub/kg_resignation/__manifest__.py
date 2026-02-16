# -*- coding: utf-8 -*-
{
    'name': "Employee resignation",
    'depends': ['base', 'hr', 'kg_indiaclub_hrms'],
    'version': '16.0.1.0.0',
    'author': 'Aparna',
    'description': "Resignation",
    'category': 'Employee/Resignation',

    'data': [
        'security/ir.model.access.csv',
        'report/gratuity_report.xml',
        'report/gratuity_report_template.xml',
        'data/ir_sequence.xml',
        'views/hr_contract.xml',
        'views/hr_resignation.xml',
        'views/menu.xml',
    ],

    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False
}
