from odoo import api, fields, models, _


class FoodProductionCateg(models.Model):
    _name = 'food.production.categ'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', required=True)