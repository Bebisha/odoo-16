{
    'name': "School Management",
    'version': '16.1.0.1.0.0',
    'depends': ['base'],
    'author': " Klystron Gobal ",
    'category': 'Category',
    'summary': 'Record Student Details',
    "description": """To manage School""",
    'installable': True,
    'application': True,
    'auto_install': False,
    'data': [
        'security/ir.model.access.csv',
        'views/kg_school_management_student_views.xml',
        'views/school_management_menu.xml',
    ]

}
