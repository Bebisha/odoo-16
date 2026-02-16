# -*- coding: utf-8 -*-
from odoo import api, models
from odoo.osv import expression



class IrRule(models.Model):
    """Inherits the ir rule for restricting the user from accessing data."""
    _inherit = 'ir.rule'

    @api.model
    def _compute_domain(self, model_name, mode):
        """Overrides the domain method to allow only read access to the user."""
        # reports = self.env['ir.model'].sudo().search([])
        res = super()._compute_domain(model_name, mode)
        model = ['res.users.log', 'res.users', 'mail.channel', 'mail.alias',
                 'bus.presence', 'res.lang',
                 'mail.channel.member']
        if self.env.user.has_group('kg_auditing.group_users_readonly'):
            if mode in ('write', 'create', 'unlink') and model_name not in model:
                self.env.cr.execute("SELECT model FROM ir_model WHERE transient = TRUE;")
                results = self.env.cr.fetchall()
                report_models = [row[0] for row in results]
                if model_name not in report_models:
                    return expression.AND([res, expression.FALSE_DOMAIN])
        return res
