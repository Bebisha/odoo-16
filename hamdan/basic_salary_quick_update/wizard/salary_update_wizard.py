# -*- coding: utf-8 -*-

from odoo import models, fields, api


class SalaryUpdateWizard(models.TransientModel):
    _name = 'salary.update.wizard'

    type = fields.Selection(
        string='Type',
        selection=[('fixed', 'Fixed Amount'),
                   ('percent', 'Percent'), ],
        required=True,default='percent' )

    percent = fields.Float(
        string='Percent',
        required=False)
    amount = fields.Float(
        string='Amount',
        required=False)

    contract_ids = fields.Many2many(
        comodel_name='hr.contract',
        string='Contracts')

    def apply_update(self):
        for contract in self.contract_ids:
            basics = contract.salary_rule_ids.filtered(lambda x: x.rule_type_id.category_id.code == 'BASIC')
            if basics and self.type == 'fixed':
                for basic in basics:
                    basic.sudo().update({'amount': basic.amount + self.amount})
            elif basics and self.type == 'percent':
                for basic in basics:
                    wage_addition = basic.amount * (self.percent / 100)
                    basic.sudo().update({'amount': basic.amount + wage_addition})

