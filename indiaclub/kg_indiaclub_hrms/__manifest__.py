# -*- coding: utf-8 -*-
{
    'name': "IndiaClub Kg HRMS",

    'author': "SHARMI SV",
    'website': 'https://www.klystronglobal.com',

    'version': "16.0.1.0.0",

    # any module necessary for this one to work correctly
    'depends': ['base', 'hr', 'hr_contract', 'mail', 'hr_holidays', 'hr_contract', 'hr_payroll', 'l10n_ae_hr_payroll'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',

        'data/sequence.xml',
        'data/employee_sequence.xml',
        'data/hr_salary_rule.xml',
        'data/cron.xml',

        'report/exit_interview_report.xml',
        'report/leave_application_report.xml',
        'report/report.xml',

        'views/menuitem_views.xml',
        'views/hr_employee_views.xml',
        'views/exit_interview_form_views.xml',
        'views/res_config_settings.xml',
        'wizard/sif_reoport_wizrd.xml',

        'wizard/payslip_report_wizard_views.xml',
        'wizard/menu.xml',

    ],
}
