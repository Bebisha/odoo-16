{
    'name': 'KG Contact Analysis',
    'version': '16.0.1.0.0',
    'sequence': 1,
    'depends': [
        'base', 'crm', 'sales_team', 'contacts','website_crm_partner_assign',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/data.xml',
        'views/crm_lead_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_partner_views.xml',
        'views/crm_service_views.xml',
        'views/crm_stage_views.xml',
        'reports/report.xml',
        'wizard/service_select_wizard.xml',
    ],
    'installable': True,
    'application': True
}
