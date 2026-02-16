from odoo import models, fields,api,_


class AccountMove(models.Model):
    _inherit = "account.move"

    show_product_image = fields.Boolean(string='Show Product Image')

    # @api.onchange('product_image')
    # def onchange_related_partner_id(self):
    #     return {'domain': {'move_id': [('product_image_line', '=', 'false')]}}





class AccountMove(models.Model):
    _inherit = "account.move.line"

    # product_image_line= fields.Many2one(string='Show Product Image')
    product_image = fields.Binary(string='Product Image', related='product_id.image_1920', readonly=True)
    show_product_image_rel = fields.Boolean(string='Product Image', related='move_id.show_product_image', readonly=True)

    # @api.onchange('show_product_image')
    # def onchange_related_partner_id(self):
    #     return {'domain': {'move_id': [('product_image', '=', 'false')]}}






