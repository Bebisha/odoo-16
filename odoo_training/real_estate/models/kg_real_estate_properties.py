from odoo import fields, models, api
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class KgProperties(models.Model):
    _name = "real.estate"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "real estate properties"
    _order = "id desc"

    name = fields.Char(string='Title', required=True)
    description = fields.Text(string='Description')
    property_type = fields.Char(string="Property Type")
    postcode = fields.Char(string="Postcode")
    bedroom = fields.Integer(string='Bedroom', default='2')
    facades = fields.Integer(string='Facades')
    living_area = fields.Integer(string='Living area(sqm)')
    garden_area = fields.Integer(string='Garden area(sqm)')
    expected_price = fields.Integer(string='Expected Price', required=True)
    selling_price = fields.Float(string='Selling Price', readonly=True)
    tags_ids = fields.Many2many('real.tags', string="Tags")
    available_form = fields.Datetime(string='Available Form', default=fields.Datetime.now)
    active = fields.Boolean(string='Active', default=True)
    garden = fields.Boolean(string='Garden', defult=True)
    garage = fields.Boolean(string='Garage', defult=True)
    garden_orientation = fields.Selection([('north', "North"), ('south', "South")], string='Garden Orientation')
    status = fields.Selection([('accept', "Accept"), ('refused', "Refused")], string='Status', copy=False,
                              default=False)
    user_id = fields.Many2one('res.users', string='Salesperson', required=True, default=lambda self: self.env.user )
    partner_id = fields.Many2one("res.partner", string="Buyer")
    state = fields.Selection([('new', 'New'), ('offerrecived', 'Offer Received'), ('offer', 'Offer Accepted'),
                              ('sold', 'Sold'), ('cancel', 'Canceled')], string='Status', default='new')
    offer_line_ids = fields.One2many('offer.line', 'offer_id', string="Offer line")
    deadline = fields.Date(string='Deadline', )
    validity_days = fields.Integer(string='Validity(days)', compute="compute_validity_days")
    type_id = fields.Many2one('property.type', string="Property Type")
    total_area = fields.Integer(string='Total Area(sqm)', compute="compute_total_area")
    offer_price = fields.Float(string="Best Offer", compute="compute_offer_price")
    percentage = fields.Float(string='Percentage', required=True, default=100.0)



    @api.depends('living_area', 'garden_area')
    def compute_total_area(self):
        for rec in self:
            rec.total_area = rec.garden_area + rec.living_area

    @api.onchange('garden')
    def select_is_garden_boolean(self):
        for rec in self:
            if rec.garden:
                rec.garden_area = 10
                rec.garden_orientation = "north"

            else:
                rec.garden_area = 0
                rec.garden_orientation = ''

    @api.depends('offer_line_ids.expected_price')
    def compute_offer_price(self):
        for rec in self:
            rec.offer_price = max(rec.offer_line_ids.mapped("expected_price"), default=0.0)

    def action_sold(self):
        if "cancel" in self.mapped("state"):
            raise UserError("Canceled properties cannot be sold.")
        return self.write({"state": "sold"})

    def action_cancel(self):
        if "sold" in self.mapped("state"):
            raise UserError("Sold properties cannot be canceled.")
        return self.write({"state": "cancel"})


    @api.constrains('expected_price')
    def check_expected_price(self):
        for rec in self:
            if rec.expected_price <= 0:
                raise ValidationError("The  Expected price must be positive")


    @api.constrains('selling_price')
    def check_selling_price(self):
        for rec in self:
            if rec.selling_price < 0.9 * rec.expected_price:
                raise ValidationError("The selling price must be at least 90% of expected price!")

    @api.ondelete(at_uninstall=False)
    def _check_state(self):
        for rec in self:
            if rec.state not in ['new','cancel']:
                raise ValidationError("Only delete new and cancel state")