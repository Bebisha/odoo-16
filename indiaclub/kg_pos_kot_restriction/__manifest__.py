{
    'name': 'POS KOT Print Category Restriction Removal',
    'version': '16.0.1.0.0',

    'depends': ['base', 'point_of_sale','account','pos_restaurant'],

    'data': [
    ],

    'assets':{
        'point_of_sale.assets': [
                'kg_pos_kot_restriction/static/src/js/models.js',
            ],
            },

    'author': 'Klystron',
    'website': 'https://odoo-community.org/',

    'installable': True,
    'application': True,
}