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
    "name":  "Website CCAvenue IFrame Checkout Payment Acquirer",
    "summary":  """Payment Acquirer: CCAvenue iFrame Checkout""",
    "category":  "Website",
    "version":  "1.0.2",
    "author":  "Webkul Software Pvt. Ltd.",
    "license":  "Other proprietary",
    "website":  "https://store.webkul.com",
    "description":  """CAvenue IFrame Checkout.""",
    "live_test_url":  "http://odoodemo.webkul.com/?module=payment_ccavenue_checkout",
    "depends":  ['payment','sale'],
    "data":  [
        'views/payment_views.xml',
        'views/payment_ccavenue_templates.xml',
        'views/saleorder.xml',
        'data/payment_provider_data.xml',
    ],
    'external_dependencies': {
        'python': ['pycryptodome']
    },
    "images":  ['static/description/Banner.gif'],
    "price" : 149,
    "currency":"USD",
    "application":  True,
    "installable":  True,
    "auto_install":  False,
    "pre_init_hook":  "pre_init_check",
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
}
