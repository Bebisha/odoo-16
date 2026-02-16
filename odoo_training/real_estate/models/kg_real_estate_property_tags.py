from odoo import fields, models , api

class KgSetting(models.Model):
    _name = "real.tags"
    _description = "real estate setting"
    _order = "name "

    name = fields.Char(string='Title', required=True)
    color = fields.Integer(string='Color')
    active = fields.Boolean(string='Active', defult=True)

    _sql_constraints = [
        ('unique_property_tags_name', 'unique (name)', "Tag name already exists !")
    ]