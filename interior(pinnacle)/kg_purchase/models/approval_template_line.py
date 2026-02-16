# -*- coding: utf-8 -*-
from odoo import models, fields


class ApprovalInheritTempLine(models.Model):
    _inherit = 'approval.template.line'

    is_approval = fields.Boolean(string='Condition Approval')
    reject_notify = fields.Boolean(string='Reject Notify')
    internal_approval = fields.Boolean(string='Internal Approval')
    order = fields.Integer('Order')
    # project_id = fields.Many2one('project.project')
