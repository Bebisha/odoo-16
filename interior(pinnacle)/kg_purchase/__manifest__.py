# -*- coding: utf-8 -*-
{
    'name': "KG PURCHASE",
    'summary': """
        Cutomization of PURCHASE""",

    'description': """
        Cutomization of Purchase
    """,
    'author': "ANAL JOY",
    'website': "https://www.klystronglobal.com",
    'category': 'Project',
    'version': '16.0.0.0',
    'depends': ['base', 'purchase', 'kg_crm', 'planning', 'fleet', 'documents'],

    'data': [
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'data/lpo_paper_format.xml',
        'wizard/create_bill.xml',
        'wizard/reject_comment.xml',
        'wizard/split_create_bill.xml',
        'reports/lpo_template.xml',
        'reports/lpo_report_template.xml',
        'reports/lpo_request_templates.xml',
        'views/planning.xml',
        'views/mobilization_expense.xml',
        'views/purchase.xml',
        'views/res_conf_views.xml',
        'views/approval_template_line.xml',
        'views/project_project_views.xml'
    ],
}
