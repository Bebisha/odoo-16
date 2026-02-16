# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


{
    'name': 'Pinnacle Estimation Summary Report',
    'version': '1.8',
    'category': 'Report',
    'sequence': 15,
    'summary': 'Pinnacle Report',
    'depends': [
        'crm','mail','product','purchase','web_approval','sale','sale_discount_total','kg_crm'
    ],
    'data' :
            [
        'report/report.xml',
        'report/pinnacle_estimation_summary_report_template.xml',
            ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}

