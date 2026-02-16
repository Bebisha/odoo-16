from odoo import models, fields


class InheritProductSupplierInfo(models.Model):
    _inherit = "product.supplierinfo"

    active = fields.Boolean(default=True)
