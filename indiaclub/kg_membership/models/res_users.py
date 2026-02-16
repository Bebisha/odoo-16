from odoo import _, api, fields, models
from datetime import datetime

class Users(models.Model):
    _name = 'res.users'
    _inherit = ['res.users']

    maximum_no_corporate = fields.Integer(string='Maximum No of Corporate Members')