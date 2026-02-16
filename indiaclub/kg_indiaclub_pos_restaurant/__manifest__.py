{
    'name': 'IndiaClub Kg POS Restaurant',
    'version': '16.0.1.0.0',

    'depends': ['base', 'point_of_sale','pos_restaurant'],

    'author': 'Klystron',
    'website': 'https://odoo-community.org/',

    'installable': True,
    'auto_install': True,

    'data': [ ],

    'assets': {
        'point_of_sale.assets': [
            'kg_indiaclub_pos_restaurant/static/src/js/models.js',
            'kg_indiaclub_pos_restaurant/static/src/xml/multiprint.xml',
        ],
    }
}
