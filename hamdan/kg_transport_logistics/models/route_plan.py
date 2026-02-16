from odoo import models, fields


class HazardType(models.Model):
    _name = 'route.plan'
    _description = 'Route Plan'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Name",)
    code = fields.Char(string="Code")
    kms = fields.Float(string="Kms")

    resting_stop_ids = fields.One2many('resting.detail', 'route_plan_id', string="Stop/Resting locations")
