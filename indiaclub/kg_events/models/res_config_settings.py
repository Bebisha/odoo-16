from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'


    terms_conditions_event = fields.Html(string='Terms and Conditions')
    event_products = fields.Many2one('product.product', string='Event Product')
    event_product_price = fields.Float(string='Event Amount')
    event_discount_approver = fields.Many2one('res.users',string='Event Discount Approver')
    event_account_id = fields.Many2one('account.account',string='Event Account')

    @api.onchange('event_products')
    def onchange_product_price(self):
        for rec in self:
            if rec.event_products:
                rec.event_product_price = rec.event_products.list_price

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        terms_conditions_event = params.get_param('kg_events.terms_conditions_event', default=False)
        product = params.get_param('kg_events.event_products', default=False)
        product_price = params.get_param('kg_events.event_product_price')
        discount_approver = params.get_param('kg_events.event_discount_approver', default=False)
        event_account_id = params.get_param('kg_events.event_account_id', default=False)

        res.update(
            terms_conditions_event=terms_conditions_event,
            event_products=int(product),
            event_product_price=product_price,
            event_discount_approver=int(discount_approver),
            event_account_id=int(event_account_id),
        )
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("kg_events.terms_conditions_event", self.terms_conditions_event)
        self.env['ir.config_parameter'].sudo().set_param("kg_events.event_products", self.event_products.id)
        self.env['ir.config_parameter'].sudo().set_param('kg_events.event_product_price', self.event_product_price)
        self.env['ir.config_parameter'].sudo().set_param('kg_events.event_discount_approver', self.event_discount_approver.id)
        self.env['ir.config_parameter'].sudo().set_param('kg_events.event_account_id', self.event_account_id.id)
