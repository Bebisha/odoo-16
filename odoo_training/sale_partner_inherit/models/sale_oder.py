from odoo import models, fields,api,_


class SaleOrder(models.Model):
    _inherit = "sale.order"

    attenction_id = fields.Many2one('res.partner',  string='Res attenction' )

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id:
            return {'domain': {'attenction_id': [('parent_id', '=', self.partner_id.id)]}}
        else:
            return {'domain': {'attenction_id': []}}