# -*- coding: utf-8 -*-
from odoo import models, fields, api, Command
from odoo.osv import expression


class MailMessage(models.Model):
    _inherit = 'mail.message'

    pinned_partner_ids = fields.Many2many(
        'res.partner', 'mail_message_res_partner_pinned_rel', string='Pinned By')
    pinned = fields.Boolean(
        'Pinned', compute='_compute_pinned', search='_search_pinned', compute_sudo=False,
        help='Current user has a pinned this message')

    @api.depends('pinned_partner_ids')
    @api.depends_context('uid')
    def _compute_pinned(self):
        """ Compute if the message is pinned by the current user. """
        # TDE FIXME: use SQL
        pinned = self.sudo().filtered(lambda msg: self.env.user.partner_id in msg.pinned_partner_ids)
        for message in self:
            message.pinned = message in pinned

    @api.model
    def _search_pinned(self, operator, operand):
        if operator == '=' and operand:
            return [('pinned_partner_ids', 'in', [self.env.user.partner_id.id])]
        return [('pinned_partner_ids', 'not in', [self.env.user.partner_id.id])]

    def _get_message_format_fields(self):
        res = super()._get_message_format_fields()
        res.append('pinned_partner_ids')  # list of partner ids for whom the message is pinned
        return res

    def toggle_message_pin(self):
        self.check_access_rule('read')
        pinned = not self.pinned
        if pinned:
            self.sudo().write({'pinned_partner_ids': [Command.link(self.env.user.partner_id.id)]})
        else:
            self.sudo().write({'pinned_partner_ids': [Command.unlink(self.env.user.partner_id.id)]})

        self.env['bus.bus']._sendone(self.env.user.partner_id, 'mail.message/toggle_message_pin', {
            'message_ids': [self.id],
            'pinned': pinned,
        })
