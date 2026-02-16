# -*- coding: utf-8 -*-
{
    'name': 'Equipment User Access Control',
    'version': '1.0.0',
    'category': 'Maintenance',
    'summary': 'Restrict Equipment visibility to record owner',
    'description': """
        This module restricts users to view only their own equipment based on the owner user.
    """,
    'depends': [
        'maintenance','hr','kg_crm'
    ],
    'data': [
        'security/maintenance.xml',
    ],
    'installable': True,
    'application': False,
}
