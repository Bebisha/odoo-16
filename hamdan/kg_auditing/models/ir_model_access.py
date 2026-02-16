# -*- coding: utf-8 -*-
from odoo import api, models


class IrModelAccess(models.Model):
    """Inherits the ir model access for restricting
     the user from accessing data."""
    _inherit = 'ir.model.access'

    @api.model
    def check(self, model, mode, raise_exception=True):
        """Overrides the default check method to allow
         only read access to the user."""
        res = super().check(model, mode, raise_exception=raise_exception)
        report_models = ['kg.stock.report', 'purchase.register']
        if self.env.user.has_group('kg_auditing.group_users_readonly') \
                and mode in ('write', 'unlink', 'create'):
            if model not in report_models:
                return False
        return res
