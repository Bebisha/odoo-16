# -*- coding: utf-8 -*-
{
    'name': 'Attachment Preview',
    'version': '16.0.3',
    'sequence': 1,
    'category': 'Services/Tools',
    'summary': """This module adds a new widget, "many2many_attachment_preview", which enables the user to view attachments without downloading them.""",
    'description': """ User can preview a document without downloading. """,
    'author': 'Aravind',
    'license': 'LGPL-3',

    'data':['views/previews.xml',],
    'assets': {
        'web.assets_backend': [
            'arv_m2m_attachment_preview/static/src/**/*',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
