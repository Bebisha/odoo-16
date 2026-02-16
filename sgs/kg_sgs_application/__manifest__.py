# -*- coding: utf-8 -*-

{
    'name': 'Sgs Application',
    'version': '16.0.1.1.0',
    # 'category': 'Generic Modules/Human Resources',
    'summary': """
        Applications
    """,
    'description': """sgs application""",
    'author': 'vishnu',
    'company': '',
    'maintainer': '',
    'website': '',
    'depends': ['base', 'mail', 'website', 'portal', 'contacts', 'web_editor'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',

        'data/sequence.xml',
        'data/cron.xml',
        'data/sgs_portal_menu.xml',

        'views/sgs_portal_appliaction_tree_view.xml',
        'views/sgs_my_application_tree.xml',
        'views/view_application.xml',
        'views/employee_portal_views.xml',
        'views/sgs_application.xml',
        'views/sgs_section.xml',
        'views/product.xml',
        'views/product_category.xml',
        'views/sub_category.xml',
        'views/partner.xml',
        'views/sgs_evaluation_views.xml',
        'views/sgs_communication.xml',
        'views/readonly_portal_view.xml',
        'views/import_application_template.xml',
        'views/update_application_template.xml',
        'views/application_portal_view.xml',
        'views/certificate.xml',
        'views/users.xml',
        'views/portal_dashboard_template.xml',
        'views/validation.xml',
        'views/standard_views.xml',
        'views/error_template.xml',
        'wizard/import_file_views.xml'

    ],
    'installable': True,
    # 'images': ['static/description/banner.png'],
    'auto_install': False,
    'application': False,
    'license': 'AGPL-3',
    'assets': {
        'web.assets_frontend':
            [

                'kg_sgs_application/static/src/js/ckeditor.js',
                # 'kg_sgs_application/static/src/js/edit_tools.js',
                'kg_sgs_application/static/src/js/application_test.js',
                'kg_sgs_application/static/src/js/get_values.js',
                'kg_sgs_application/static/src/js/portal_reject_button.js',
                'kg_sgs_application/static/src/js/section_template.js',
                'kg_sgs_application/static/src/js/emp_dashboard.js',
                'kg_sgs_application/static/src/js/portal_dashboard.js',
                'kg_sgs_application/static/src/js/dynamic_values.js',
                'kg_sgs_application/static/src/js/product_form.js',
                'kg_sgs_application/static/src/js/partner_form.js',
                'kg_sgs_application/static/src/js/addnew_mail.js',
                'kg_sgs_application/static/src/js/Import_applications.js',
                'kg_sgs_application/static/src/js/update_application.js',
                'kg_sgs_application/static/src/js/portal_tree_.js',
                'kg_sgs_application/static/src/js/timeline.js',
                'kg_sgs_application/static/src/js/unlink_product.js',
                'kg_sgs_application/static/src/js/view_partner.js',
                'kg_sgs_application/static/src/js/duplicate.js',
                'kg_sgs_application/static/src/js/edit_file.js',
                'kg_sgs_application/static/src/js/delete_product.js',
                'kg_sgs_application/static/src/js/import_values_dynamic.js',
                'kg_sgs_application/static/src/js/previous_applications.js',
                # 'kg_sgs_application/static/src/xml/timer_template.xml',
                # 'kg_sgs_application/static/src/js/description.js',
                # 'kg_sgs_application/static/src/scss/popup.css',
                'kg_sgs_application/static/src/scss/portal_template.css',
                # 'kg_sgs_application/static/src/scss/portal_template.css',
                # 'kg_sgs_application/static/src/xml/pop_up.xml',
                # 'kg_sgs_application/static/src/js/popup.js'

            ],
    },

}
