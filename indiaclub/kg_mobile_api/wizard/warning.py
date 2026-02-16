from odoo import models, fields, api


class SessionTimeoutWizard(models.TransientModel):
    _name = 'session.timeout.wizard'
    _description = 'Session Timeout Wizard'

    message = fields.Text(string='Warning Message', readonly=True)

    @api.model
    def create(self, vals):
        session = self.env['ir.http'].session_info()
        message = "Your session has timed out due to inactivity. Please log in again."
        vals['message'] = message
        return super(SessionTimeoutWizard, self).create(vals)
