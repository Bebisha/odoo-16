import uuid

from odoo import models, fields, api
from odoo.api import model_create_single
from odoo.exceptions import UserError


class AccountPaymentEvent(models.Model):
    _inherit = 'account.payment'

    event_id = fields.Many2one('event.event', string='Event', copy=False, tracking=True)
    access_token = fields.Char('Security Token', copy=False, compute="_portal_ensure_token", store=True)

    @api.onchange('event_id')
    def onchange_event_id(self):
        """ Function to limit access of changing event_id to accounts admin """
        if not self.env.user.has_group('account.group_account_manager'):
            raise UserError("Only Administrator can change an event in payments!")

    @api.depends('access_token')
    def _portal_ensure_token(self):
        """ Get the current record access token """
        for rec in self:
            if not rec.access_token:
                rec.sudo().write({'access_token': str(uuid.uuid4())})
            else:
                rec.access_token = rec.access_token


class AccountTaxEvent(models.Model):
    _inherit = 'account.tax'

    is_final_invoice = fields.Boolean(string='Final Invoice Events')

