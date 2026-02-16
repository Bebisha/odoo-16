# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2022-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################

{
    'name': "Multi Branch Operations",
    'version': "16.0.1.1.0",
    'summary': """ Multiple Branch Unit Operation Setup for All 
                   Modules In Odoo""",
    'description': """Multiple Branch Unit Operation Setup for All 
                      Modules In Odoo, Branch, Branch Operations, 
                      Multiple Branch, Branch Setup""",
    'author': "Cybrosys Techno Solutions",
    'company': "Cybrosys Techno Solutions",
    'maintainer': "Cybrosys Techno Solutions",
    'website': "https://www.cybrosys.com",
    'category': 'Tools',
    'depends': ['sale_management','hr',
                'sale_stock', 'purchase_stock','analytic',
                'stock_account','bi_material_purchase_requisitions', 'kg_dunlop', 'knk_purchase_return', 'property_management'],
    'data': [
        'security/branch_security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/operation_type.xml',
        'data/acknowledgement_mail.xml',
        'data/send_transfer_mail.xml',
        'views/res_branch_views.xml',
        'views/res_config_settings_views.xml',
        'views/branch_material_purchase_requisition_views.xml',
        'views/branch_transfer.xml',
        'views/branch_product_template_views.xml',
        'views/branch_res_partner_views.xml',
        'views/hr_employee_views.xml',
        'views/branch_sale_order_views.xml',
        'views/branch_purchase_order_views.xml',
        'views/branch_res_users_views.xml',
        'views/branch_stock_picking_views.xml',
        'views/branch_account_move_views.xml',
        'views/branch_account_payment_views.xml',
        'views/branch_account_journal.xml',
        'views/branch_account_views.xml',
        'views/branch_stock_warehouse_views.xml',
        'views/res_branch_line_views.xml',
        'views/ir_sequence_views.xml',
        'views/branch_pos_config_view.xml',
        'views/branch_property_maintenance.xml',
        'views/branch_batch_pr_req_view.xml'
        # 'views/branch_report_template.xml',
    ],
    'images': ['static/description/banner.png'],
    'license': "AGPL-3",
    'installable': True,
    'application': False
}
