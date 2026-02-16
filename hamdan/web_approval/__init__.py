# -*- encoding: utf-8 -*-
from odoo import api, SUPERUSER_ID
from . import models, wizard

def _uninstall_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    # remove all activities linked to approval
    activity_ids = env['mail.activity'].search([('activity_category', '=', 'approval')])
    activity_ids.unlink()
