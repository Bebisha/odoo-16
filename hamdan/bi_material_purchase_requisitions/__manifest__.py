# -*- coding: utf-8 -*-

{
    'name': 'Product/Material Purchase Requisitions by Employees/Users in odoo',
    'version': '15.0.1.2',
    'category': 'Purchases',
    'summary': 'Material Purchase Requisition',
    'depends': ['sale_management', 'purchase', 'operating_unit', 'stock', 'hr', 'sale_stock', 'purchase_stock', 'sign'],
    'data': [
        # Security
        'security/purchase_requisition_security.xml',
        'security/ir.model.access.csv',
        'data/picking_type.xml',
        'data/budget_exceed_email_template.xml',

        # Edi
        'edi/purchase_requisition_template_view.xml',
        # Report
        'report/material_requisition_report.xml',
        'report/material_requisition_report_view.xml',
        'report/purchase_requisition_report.xml',
        'report/purchase_requisition_report_view.xml',
        # Views
        'views/custom_material_view.xml',
        'views/purchase_requisition_view.xml',
        'views/hr_employee_views.xml',
        'views/res_company.xml',
        'views/ir_sequence_views.xml',
        'views/stock_picking_type_views.xml',
        'views/stock_picking.xml',


        # wizard
        'wizard/batch_requisition_view.xml',
        'wizard/batch_requisition_pr_view.xml',
        # 'wizard/gsm_wizard_views.xml',
        'wizard/product_stock_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
}
