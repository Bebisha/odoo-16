# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from datetime import datetime

import logging

from odoo import fields, models

_logger = logging.getLogger(__name__)


class MailActivityInherit(models.Model):
    _inherit = "mail.activity"

    assigned_to = fields.Many2many(
        'res.users', string='Second Approvers',
        default=lambda self: self.env.user,
        index=True)
