# -*- coding: utf-8 -*-
from odoo import models, fields, api


class PurchaseDetailsWizard(models.Model):
    """ creating wizard to show purchase details """
    _name = 'purchase.details.wizard'
    _description = 'purchase.details.wizard'

    purchase_details_ids = fields.One2many('purchase.order', 'project_details_wizard_id', string="Purchase Details",
                                           domain=lambda self: [('state', '!=', 'cancel')],
                                           related='project_id.purchase_details_ids')
    project_id = fields.Many2one('project.project')
    is_purchase_details = fields.Boolean(string='Is Purchase')
    variation_category_line_ids = fields.One2many('estimation.category.line', 'project_estimation_catgry_ids',
                                                  copy=True)
    category_line_ids = fields.One2many('estimation.category.line', 'project_estimation_catgry_ids',
                                        copy=True)
