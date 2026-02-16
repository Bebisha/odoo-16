{
    'name': 'KG Purchase Order Revision',
    'author': 'Klystron Global',
    'category': '',
    'version': '16.0.1.0.0',
    'description': """ Hamdan Purchase Order Revision customisation module """,
    'summary': """Hamdan Purchase Order Revision """,
    'sequence': 1,
    'website': 'https://www.klystronglobal.com/',
    'depends': ['base', 'kg_base', 'purchase', 'kg_dunlop'],
    'license': 'LGPL-3',
    'data': [
        'security/ir.model.access.csv',
        'views/purchase_order_views.xml',
        'views/po_revised.xml',
        'views/po_revised_line.xml'
    ],
    "images": ['static/description/icon.png'],

}
