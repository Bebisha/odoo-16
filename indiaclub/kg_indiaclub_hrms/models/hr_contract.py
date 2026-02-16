from odoo import models, fields, api, _


class KGhrcontract(models.Model):
    _inherit = "hr.contract"

    wage = fields.Monetary('Basic Salary', required=True, tracking=True, help="Employee's monthly gross wage.")
    l10n_ae_number_of_days = fields.Integer(string="Notice Period",
                                            help="Number of days of basic salary to be added to the end of service provision per year")
