# -*- coding: utf-8 -*-
{
    'name': 'KG Marketing',
    'version': '16.1.1',
    'category': 'Marketing',
    'depends': ['mass_mailing'],
    'data': [
        'security/drip_mailing_history_security.xml',
        'security/drip_template_security.xml',
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'data/mail_template_data.xml',
        'views/drip_mailing_history_views.xml',
        'views/mailing_contact_views.xml',
        'views/drip_template_views.xml',
        'views/mailing_list_templates_views.xml',
        'views/mailing_list_views.xml',
    ],
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False
}
