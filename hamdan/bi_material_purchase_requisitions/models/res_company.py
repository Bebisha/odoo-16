from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'

    destination_location_id = fields.Many2one('stock.location', string="Destination Location")
    # code = fields.Char(string="Company Code")
    #
    # @api.constrains('code')
    # def _check_company_code_length(self):
    #     if len(self.code) > 3:
    #         raise ValidationError(_("Company Code length cannot exceed 3 characters"))
