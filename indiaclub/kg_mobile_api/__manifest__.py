# -*- coding: utf-8 -*-
#################################################################################
# Author      : Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# Copyright(c): 2015-Present Webkul Software Pvt. Ltd.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <https://store.webkul.com/license.html/>
#################################################################################
{
    "name": "KG Mobile API",
    "summary": """KG Mobile API Token Wise""",
    "category": "Website",
    "version": "1.0.0",
    "author": "Klystron Global",
    "license": "Other proprietary",
    "website": "https://klystronglobal.com",
    "depends": ['web', 'base'],
    "data": [
        'security/ir.model.access.csv',
        'wizard/warning.xml',
        'views/res_users.xml',
        # 'views/res_partner.xml',
        'views/res_company.xml',
    ],
    'assets': {
        # 'web.assets_backend': ['kg_mobile_api/static/src/js/session_timeout.js', ],
    },
    "images": ['static/description/Banner.gif'],
    "price": 149,
    'http_routing_controllers': ['kg_mobile_api.controllers.SessionTimeoutController'],
    "application": True,
    "installable": True,
    "auto_install": False,
}
