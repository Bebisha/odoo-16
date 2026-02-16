{
    'name': 'KG HRMS',
    'version': '16.0.1.0.0',

    'depends': [
        'hr_payroll'
    ],
    'data': [
        'security/ir.model.access.csv',
        'report/report.xml',
        'report/payroll_comparison_report.xml',
        'report/payroll_comparison_wizard.xml',
    ],
    'installable': True,
    'license': 'AGPL-3',
    'application': True
}
