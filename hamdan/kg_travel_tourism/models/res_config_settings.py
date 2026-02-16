from odoo import api, fields, models, _
from ast import literal_eval
from odoo.addons.base.models.res_partner import _tz_get


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    air_ticket_product_id = fields.Many2one('product.product', string='Air Ticket')
    bus_ticket_product_id = fields.Many2one('product.product', string='Bus Ticket')
    rental_ticket_product_id = fields.Many2one('product.product', string='Rental Ticket')

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        air_ticket_product_id = params.get_param('air_ticket_product_id', default=False)
        bus_ticket_product_id = params.get_param('bus_ticket_product_id', default=False)
        rental_ticket_product_id = params.get_param('rental_ticket_product_id', default=False)
        res.update(
            air_ticket_product_id=int(air_ticket_product_id),
            bus_ticket_product_id=int(bus_ticket_product_id),
            rental_ticket_product_id=int(rental_ticket_product_id),
        )
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("air_ticket_product_id", self.air_ticket_product_id.id)
        self.env['ir.config_parameter'].sudo().set_param("bus_ticket_product_id", self.bus_ticket_product_id.id)
        self.env['ir.config_parameter'].sudo().set_param("rental_ticket_product_id", self.rental_ticket_product_id.id)
