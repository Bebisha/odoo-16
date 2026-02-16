{
    "name": "Vendor Portal",
    'version': '16.0.1.0',
    "depends": ["website"],
    'author': "Klystron Global",
    'maintainer': "Aparna",
    'data': [
        'views/website_views.xml',
        'views/vendor_website_views.xml',
        'views/vendor_registration_views.xml',
    ],
    'sequence': -99,
    'installable': True,
    'application': True,
}
