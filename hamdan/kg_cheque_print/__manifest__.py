# Ashish Thomas
{
    "name": "Kg Cheque Layout",
    "summary": "Set Layout for Cheque",
    "version": "16.0.1.0.0",
    'category': 'Accounting/Accounting',
    "author": "Klystron Global",
    "license": "AGPL-3",
    "depends": ["account_check_printing", "kg_base", 'account'],
    "data": [
        'security/ir.model.access.csv',
        'views/cheque_layout_view.xml',
        'views/journal_views.xml',
        'reports/cheque_payment_temp.xml',
             ],
    "installable": True,
}
