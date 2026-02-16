# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging

from odoo import api, models, modules, _

_logger = logging.getLogger(__name__)


class Users(models.Model):
    _inherit = 'res.users'

    @api.model
    def systray_get_activities(self):
        for activity in self:
            print(activity['model'])
        activities = super(Users, self).systray_get_activities()
        return activities
