from datetime import date
from odoo import _, api, fields, models


class StockQuant(models.Model):
    _inherit = 'stock.quant'

    consumed = fields.Boolean(string="Consumed")

    @api.model
    def _get_inventory_fields_write(self):
        """ Returns a list of fields user can edit when editing a quant in `inventory_mode`."""
        res = super(StockQuant, self)._get_inventory_fields_write()
        res += ['quantity', 'consumed']
        return res


class KGLocationInherit(models.Model):
    _inherit = "stock.location"

    def _get_next_inventory_date(self):
        """ Used to get the next inventory date for a quant located in this location. It is
        based on:
        1. Does the location have a cyclic inventory set?
        2. If not 1, then is there an annual inventory date set (for its company)?
        3. If not 1 and 2, then quants have no next inventory date."""
        if self.usage not in ['internal', 'transit']:
            return False
        if self.next_inventory_date:
            next_inventory_date = self.next_inventory_date
        else:
            next_inventory_date = date.today()
        return next_inventory_date
