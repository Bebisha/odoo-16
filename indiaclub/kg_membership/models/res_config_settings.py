from odoo import api, fields, models, _
from ast import literal_eval



class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    grace_days = fields.Integer(string='Grace days')
    membership_account_id = fields.Many2one('account.account',store=True,config_parameter='kg_membership.membership_account_id')
    normal_charge_id = fields.Many2one('product.product',string='Normal Charge',store=True,config_parameter='kg_membership.normal_charge_id')
    dependent_parent_id = fields.Many2one('product.product',string='Dependent Parent Charge')
    child_male_id = fields.Many2one('product.product',string='Child(Male,age bw 21-25)')
    child_female_id = fields.Many2one('product.product',string='Child(Female,age bw 21-till married)')
    entry_fee_id = fields.Many2one('product.product',string='Entry Fee')
    deposit_id = fields.Many2one('product.product',string='Deposit')
    extra_charge_ids = fields.Many2many('product.product',string='Additional Charges')
    amount = fields.Float(string='Amount')
    Years = fields.Integer(string='Years')
    penalty_product_id = fields.Many2one('product.product','Penalty Product')

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        membership_account_id = params.get_param('membership_account_id', default=False)
        grace_days = params.get_param('grace_days', default=False)
        normal_charge_id = params.get_param('normal_charge_id',default=False)
        dependent_parent_id = params.get_param('dependent_parent_id',default=False)
        child_male_id = params.get_param('child_male_id',default=False)
        child_female_id = params.get_param('child_female_id',default=False)
        entry_fee_id = params.get_param('entry_fee_id',default=False)
        deposit_id = params.get_param('deposit_id',default=False)
        extra_charge_ids = params.get_param('extra_charge_ids',default=False)
        penalty_product_id = params.get_param('penalty_product_id',default=False)
        amount = params.get_param('amount',default=False)
        res.update(
            membership_account_id=int(membership_account_id),
            grace_days=int(grace_days),
            penalty_product_id=int(penalty_product_id),
            amount=float(amount),
            normal_charge_id =int(normal_charge_id),
            dependent_parent_id =int(dependent_parent_id),
            child_male_id =int(child_male_id),
            child_female_id =int(child_female_id),
            entry_fee_id =int(entry_fee_id),
            deposit_id =int(deposit_id),
            extra_charge_ids =[(6, 0, literal_eval(extra_charge_ids))] if extra_charge_ids else [],
        )
        return res

    def set_values(self):
        res=super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("membership_account_id", self.membership_account_id.id)
        self.env['ir.config_parameter'].sudo().set_param("grace_days", self.grace_days)
        self.env['ir.config_parameter'].sudo().set_param("amount", self.amount)
        self.env['ir.config_parameter'].sudo().set_param("normal_charge_id", self.normal_charge_id.id)
        self.env['ir.config_parameter'].sudo().set_param("penalty_product_id", self.penalty_product_id.id)
        self.env['ir.config_parameter'].sudo().set_param("dependent_parent_id", self.dependent_parent_id.id)
        self.env['ir.config_parameter'].sudo().set_param("child_male_id", self.child_male_id.id)
        self.env['ir.config_parameter'].sudo().set_param("child_female_id", self.child_female_id.id)
        self.env['ir.config_parameter'].sudo().set_param("entry_fee_id", self.entry_fee_id.id)
        self.env['ir.config_parameter'].sudo().set_param("deposit_id", self.deposit_id.id)
        self.env['ir.config_parameter'].sudo().set_param("extra_charge_ids", self.extra_charge_ids.ids)
        return res
