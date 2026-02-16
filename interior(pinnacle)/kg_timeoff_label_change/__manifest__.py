# -*- coding: utf-8 -*-
{
    'name': "kg_timeoff_label_change",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': [
        'base',
        'hr_holidays',
                ],

    # always loaded
    'data': [
        'data/activity_name_change.xml',
        'data/leave_name_change.xml',
        # 'security/ir.model.access.csv',
        'views/accrual_plans_form_name_change.xml',
        'views/action_time_off_name_change.xml',
        'views/allocations_name_change.xml',
        'views/empl_profile_stat_btn_namechange.xml',
        'views/filter_name_change.xml',
        'views/form_time_off_name_change.xml',
        'views/list_view_namechange.xml',
        'views/master_leave_type_name_change.xml',
        'views/menu_time_off_name_change.xml',
        'views/views.xml',
        'views/templates.xml',
        'views/wizard_name_change_new_leave.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'assets': {
        'web.assets_backend':[
            'kg_timeoff_label_change/static/src/js/time_off_name.js',
        ]
    }
}
