# -*- coding: utf-8 -*-
{
    'name': "Leave Settlement",
    'depends': ['base', 'hr', 'kg_indiaclub_hrms', 'hr_payroll'],
    'version': '16.0.1.0.0',
    'author': 'Aparna',
    'description': "Leave Settlement",
    'category': 'Payroll/Leave Settlement',

    'data': [
        'security/ir.model.access.csv',
        'report/report.xml',
        'report/leave_settlement_report.xml',
        'data/ir_sequence.xml',
        'views/hr_leave.xml',
        'views/leave_settlement_views.xml',
        'views/menus.xml',
    ],

    'license': 'LGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False
}
