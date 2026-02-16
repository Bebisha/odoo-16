from odoo import fields, models,api,_


class ProductReservation(models.Model):
    _name = "product.reservation"
    _description = "Product Reservation"

    name = fields.Char(string='Name of reservation')
    customer_id = fields.Many2one('res.partner',string='Customer')
    expiry_date = fields.Date(string=' Expiration Date')
    reserved_date= fields.Date(string=' Reserved Date')
    order_line_ids = fields.One2many('product.reservation.line', 'order_line_id', string='Order Line')
    description = fields.Html('Notes')

    sequence_number = fields.Char(string="Sequence Number", copy=False, index=True, readonly=False,
                                default=lambda self: _('New'))
    state = fields.Selection([('draft', 'Draft'), ('archive', 'Archive'), ('expired', 'Expired')], string='State',
                             default='draft')
    active = fields.Boolean(default=True)
    user_reservation_id = fields.Many2one('res.users',string='User Reservation',required=True, default=lambda self: self.env.user)

    # app_id = fields.Many2one('report.wizard', string='kjhyt')

    @api.model
    def create(self, vals):
        if vals.get('sequence_number', _('New')) == _('New'):
            vals['sequence_number'] = self.env['ir.sequence'].next_by_code(
                'product_reservation_number') or _('New')
        res = super(ProductReservation, self).create(vals)
        return res

    @api.model
    def _cron_expired_reservation(self):
        today = fields.Date.today()
        expired_record = self.search([('state', '!=', 'expired')])
        for rec in expired_record:
            if rec.expiry_date < today:
                rec.state = "expired"
                rec.active = False












class ProductReservationLine(models.Model):
    _name = "product.reservation.line"
    _description = "Add a line"

    quantity = fields.Integer(string='Quantity', default=1)
    unit = fields.Integer(string='Unit')
    amount = fields.Float(string='Amount')
    product_id = fields.Many2one("product.product", string="Product")
    order_line_id = fields.Many2one('product.reservation', string='Order Line')
