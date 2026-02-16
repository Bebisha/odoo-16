from odoo import fields, models, api
from odoo.exceptions import ValidationError

class KgPropertytype(models.Model):
    _name = "property.type"
    _description = "Property type"
    _order = "name"

    name = fields.Char(string='Type Name', required=True)
    color = fields.Integer(string='Color')
    property_type_ids =  fields.One2many('real.estate', 'type_id', string="Property type")
    sequence = fields.Integer('Sequence', default=1)

    offer_ids =fields.One2many('offer.line', 'property_type_id',string='Offers')
    offer_count = fields.Integer(string="Offer count", compute='compute_offer_count')

    def compute_offer_count(self):
        for rec in self:
            rec.offer_count=len(rec.offer_ids)
    @api.constrains('name')
    def check_name(self):
        for rec in self:
            names =self.search([('name','=',rec.name),('id','!=',rec.id)])
            if  names:
                raise ValidationError("Type name is already exit")


    def action_view_offer(self):
        return{
            'name':'Offer',
            'res_model' : 'offer.line',
            'type': 'ir.actions.act_window',
            'view_mode': 'tree,form',
            # 'context': {},
            'domain' : [('property_type_id', '=', self.id )],
            'target': 'current',

        }


