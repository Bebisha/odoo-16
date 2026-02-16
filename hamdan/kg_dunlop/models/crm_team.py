# -*- coding: utf-8 -*-

from odoo import models, fields


class CrmTeamInherited(models.Model):
    _inherit = 'crm.team'

    gp_target = fields.Float("GP Target")
    collection_target = fields.Float("Collection Target")


