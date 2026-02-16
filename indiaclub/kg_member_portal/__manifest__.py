{
    "name": "KG Member Portal",
    "version": "16.0.1.0.0",
    "description": "",
    "summary": "KG Portal",
    "author": "Klystron Global",
    "website": "https://www.klystronglobal.com",
    "license": "OPL-1",
    "category": "Website",
    "depends": ["base", "portal", "sale_subscription", "kg_membership","account",'membership','tax_invoice','sale','account_payment'],
    "data": [
        "security/ir.model.access.csv",
        "data/data.xml",
        "data/cron.xml",
        "views/template.xml",
        "views/sale.xml",
        "views/res_partner_views.xml",
        "views/product_views.xml",
        "views/renewal_portal.xml",
        'views/penalty_product_view.xml',
        'wizard/sale_confirmation_wizard.xml',
    ],
    'assets': {
        'kg_member_portal.portal_style_asset': [
            'kg_member_portal/static/src/scss/style.scss',
        ],
        'web.assets_frontend': [
            'kg_member_portal/static/src/js/portal.js',
        ],
    },
    "auto_install": False,
    "application": False,
}
