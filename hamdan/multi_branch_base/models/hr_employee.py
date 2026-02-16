# -*- coding: utf-8 -*-

from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    branch_id = fields.Many2one('res.branch', string='Branch')


class HrExpense(models.Model):
    _inherit = "hr.expense"

    branch_id = fields.Many2one('res.branch', string='Branch')

    @api.depends('product_id', 'account_id', 'branch_id')
    def _compute_analytic_distribution(self):
        for expense in self:
            distribution = self.env['account.analytic.distribution.model']._get_distribution({
                'product_id': expense.product_id.id,
                'product_categ_id': expense.product_id.categ_id.id,
                'account_prefix': expense.account_id.code,
                'branch_id': expense.branch_id.id,
                'company_id': expense.company_id.id,
            })
            expense.analytic_distribution = distribution or expense.analytic_distribution
