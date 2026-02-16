from odoo import models, fields,api,_


class ResPartnerBank(models.Model):
    _inherit = "res.partner.bank"

    account_name = fields.Char(string="Account Name")
    branch_code = fields.Char(string="Branch Code")
    swift_code = fields.Char(string="Swift Code")
    type = fields.Selection([('current', 'Current'), ('savings', 'Savings'), ], string="Type")
    iban_no = fields.Char(string="IBAN No.")