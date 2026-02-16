from odoo import models, fields, api, _
from odoo.exceptions import UserError


class KGTrainingType(models.Model):
    _name = 'kg.training.type'
    _description = 'Training Type'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char('Type Name', tracking=True)
    fee_product = fields.Many2one('product.template', string='Fees Product', tracking=True)
    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.company.currency_id.id)
    amount = fields.Monetary(string='Amount')

    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['kg.training.type'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise UserError(_('Training Type Should Be Unique'))

    @api.onchange('fee_product')
    def _onchange_product_amount(self):
        for rec in self:
            if rec.fee_product:
                rec.amount = rec.fee_product.list_price
