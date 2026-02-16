from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.base.models.res_partner import _tz_get


class KGBookingResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    penalty_product = fields.Many2one('product.template', string='Penalty Product')
    product_selling_price = fields.Float(string='Penalty Amount')
    background_image = fields.Image(string="Background Image")
    booking_timezone = fields.Selection(
        _tz_get, string='Timezone',
        default=lambda self: self.env.context.get('tz') or self.env.user.tz)

    @api.onchange('penalty_product')
    def onchange_product_price(self):
        for rec in self:
            if rec.penalty_product:
                rec.product_selling_price = rec.penalty_product.list_price

    @api.model
    def get_values(self):
        res = super(KGBookingResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        product = params.get_param('penalty_product', default=False)
        product_price = self.env['ir.config_parameter'].sudo().get_param('kg_booking.product_selling_price')
        background_image = self.env['ir.config_parameter'].sudo().get_param('kg_booking.background_image')
        booking_timezone = self.env['ir.config_parameter'].sudo().get_param('kg_booking.booking_timezone')
        res.update(
            penalty_product=int(product),
            product_selling_price=product_price,
            background_image=background_image,
            booking_timezone=booking_timezone
        )
        return res

    def set_values(self):
        super(KGBookingResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("penalty_product", self.penalty_product.id)
        self.env['ir.config_parameter'].sudo().set_param('kg_booking.product_selling_price', self.product_selling_price)
        self.env['ir.config_parameter'].sudo().set_param('kg_booking.background_image', self.background_image)
        self.env['ir.config_parameter'].sudo().set_param('kg_booking.booking_timezone', self.booking_timezone)
