from odoo import models, fields


class KGInheritResCompany(models.Model):
    _inherit = "res.company"

    is_ultracare = fields.Boolean(default=False, string="Ultracare")
    is_link_supplies = fields.Boolean(default=False, string="Link Supplies")
