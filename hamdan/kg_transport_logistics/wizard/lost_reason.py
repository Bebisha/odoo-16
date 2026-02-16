# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, _
from odoo.tools.mail import is_html_empty


class CrmLeadLost(models.TransientModel):
    _name = 'lost.reason'
    _description = 'Lost Reason'

    lost_reason = fields.Char(string="Lost Reason", required=True)

    def action_lost_reason(self):
        enquiry_transport = self.env['enquiry.transport'].browse(self._context.get('active_id'))
        enquiry_transport.state = 'lost'
        enquiry_transport.lost_reason = self.lost_reason

