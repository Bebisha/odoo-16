from odoo import models, fields


class BookAuthor(models.Model):
    _name = 'loan.type'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    name = fields.Char(string="Name")

