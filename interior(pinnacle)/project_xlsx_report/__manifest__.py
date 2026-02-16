
{
    'name': 'Project XLSX Report',
    'version': '16.0.1.0.0',
    'depends': ['base', 'project','sale_project'],
    'data': [
        'security/ir.model.access.csv',
        'wizards/project_xlsx_report.xml',
        'views/project_project_xlsx_report.xml',
    ],
    'installable': True,
}
