from odoo import models, fields, api, _
from odoo.exceptions import UserError


class KGTrainingFees(models.Model):
    _name = 'kg.training.fees'
    _description = 'Training Courses Fees'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char('Fees Name', tracking=True)
    type = fields.Many2one('kg.training.type', string='Type')
    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.company.currency_id.id)
    amount = fields.Monetary(string='Amount')

    @api.constrains('name')
    def _constrains_name(self):
        for rec in self:
            if rec.name:
                name_id = self.env['kg.training.fees'].search([('name', '=', rec.name)])
                if len(name_id) > 1:
                    raise UserError(_('Training Fees Should Be Unique'))

    @api.onchange('type')
    def _onchange_product_amount(self):
        for rec in self:
            if rec.type:
                rec.amount = rec.type.amount
