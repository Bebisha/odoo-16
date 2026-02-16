from odoo import models, fields


class HamdanItLocation(models.Model):
    _inherit = 'stock.location'

    is_it_loc = fields.Boolean(string="Is IT Location", default=False)
    is_it_scrap_loc = fields.Boolean(string="Is It Scrap Location", default=False)
