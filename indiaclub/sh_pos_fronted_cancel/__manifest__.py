# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies.
{
    "name": "Cancel Point of sale order From POS Screen | Point Of Sale Order Cancel From Fronted",
    "author": "Softhealer Technologies",
    "website": "https://www.softhealer.com",
    "support": "support@softhealer.com",
    "category": "point of sale",
    "license": "OPL-1",
    "summary": "pos cancel from frontend pos order cancel pos order cancel point of sale order pos order cancel from screen Cancel POS Delete POS Order POS frontend Cancel delete Point Of Sale remove pos order remove point of sale Odoo pos cancel frontend point of sale cancel frontend cancel pos frontend cancel point of sale frontend pos cancel order point of sale cancel order",
    "description": """This module helps to cancel point of sale orders from the POS screen. You can cancel the pos orders in 2 ways,

1) Cancel and Reset to Draft: When you cancel the order, first the order is canceled and then reset to the draft state.
2) Cancel and Delete: When you cancel the order then first the order is canceled and then the order will be deleted.

We provide 2 options in the cancel POS orders,

1) Cancel Delivery Order: When you want to cancel the POS order and delivery order then you can choose this option.
2) Cancel Invoice: When you want to cancel the POS order and invoice then you can choose this option.

If you want to cancel a POS order, delivery order & invoice then you can choose both options "Cancel Delivery Order" & "Cancel Invoice".""",
    "version": "16.0.3",
    "depends": ["point_of_sale", "sh_pos_order_list", "sh_pos_cancel"],

"application": True,
    "data": [
        'views/pos_order_views.xml',
    ],
    'assets': {
        'point_of_sale.assets': [
            'sh_pos_fronted_cancel/static/src/scss/pos.scss',
            'sh_pos_fronted_cancel/static/src/js/**/*.js',
            'sh_pos_fronted_cancel/static/src/xml/**/*.xml',
            'sh_pos_fronted_cancel/static/src/js/**/*.xml',
        ],
    },
    "auto_install": False,
    "installable": True,
    "images": ["static/description/background.png", ],
    "price": 20,
    "currency": "EUR"
}
