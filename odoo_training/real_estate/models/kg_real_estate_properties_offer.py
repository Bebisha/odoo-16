from odoo import fields, models, api
from dateutil.relativedelta import relativedelta
from datetime import date
from odoo.tools import float_compare
from odoo.exceptions import UserError, ValidationError



class OfferLine(models.Model):
    _name = "offer.line"
    _description = "Add a line"
    _order = "expected_price desc"

    name=fields.Char(string='Title')
    status = fields.Selection([('accept', "Accept"), ('refused', "Refused")], string='Status')
    expected_price = fields.Float(string='Expected Price', required=True)
    partner_id = fields.Many2one("res.partner", string="Buyer", required=True)
    validity_days = fields.Integer(string='Validity(days)', readonly=False, default=7)
    deadline = fields.Date(string='Deadline', compute='_compute_deadline',inverse='_inverse_deadline', readonly=False)
    offer_id = fields.Many2one('real.estate', string="Offer_id")

    property_type_id =fields.Many2one('property.type', related="offer_id.type_id", string='Property type')



    @api.depends('validity_days')
    def _compute_deadline(self):
        today = date.today()
        for rec in self:
            rec.deadline = today + relativedelta(days=rec.validity_days)

    def _inverse_deadline(self):
        for rec in self:
            today = date.today()
            rec.validity_days = (rec.deadline - today).days
    @api.depends('status')
    def action_accept(self):
        for rec in self:
            rec.status = "accept"
            rec.offer_id.partner_id = rec.partner_id
            rec.offer_id.selling_price = rec.expected_price
            rec.offer_id.state = "offer"

    @api.depends('status')
    def action_refuse(self):
        for rec in self:
            rec.status = "refused"



    @api.constrains('expected_price')
    def check_offer_price(self):
        for rec in self:
            rec.offer_id.state = "offerrecived"
            if rec.expected_price <= 0:
                raise ValidationError("The Offer Price must be positive")

    def action_view_offer(self):
        return{
            'name':'Offer',
            'res_model' : 'offer.line',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            'context': {},
            'domain' : [('property_type_id', '=', self.id)],
            'target': 'current',

        }

    @api.model
    def create(self, vals):
        if vals.get("offer_id") and vals.get("expected_price"):
            offer = self.env["real.estate"].browse(vals["offer_id"])
            # We check if the offer is higher than the existing offers
            if offer.offer_line_ids:
                max_offer = max(offer.mapped("offer_line_ids.expected_price"))
                if float_compare(vals["expected_price"], max_offer, precision_rounding=0.01) <= 0:
                    raise UserError("The offer must be higher than %.2f" % max_offer)
            offer.state = "offerrecived"
        return super().create(vals)
