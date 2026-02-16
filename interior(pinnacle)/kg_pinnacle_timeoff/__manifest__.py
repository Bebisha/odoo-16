# -*- coding: utf-8 -*-
{
    'name': "Kg Pinnacle Timeoff",

    'summary': """
        Modification to time off module""",

    'description': """
        Modification to time off module
    """,

    'author': "MINI K",
    'website': "http://www.klystronglobal.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Time off',
    'version': '15.0.0.0.0',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','hr_holidays','hr_payroll','hr_timesheet'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'report/hr_holidays_gantt_view.xml',
        'views/employee.xml',        
        'views/timeoff.xml',
        'views/leave_encash_view.xml',

        'wizard/reject_wizard.xml',
        
        'data/data.xml',
        'data/activity.xml',
    ],

}
