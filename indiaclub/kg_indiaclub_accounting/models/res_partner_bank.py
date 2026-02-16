from odoo import models, fields
class KGResPartnerBankInherit(models.Model):
    _inherit = "res.partner.bank"


    acc_type = fields.Char(string='Account Type')

class KGResBankInherit(models.Model):
    _inherit = "res.bank"

    bank_iban_number = fields.Char(string="IBAN Number")
    bank_branch = fields.Char(string='Branch')
